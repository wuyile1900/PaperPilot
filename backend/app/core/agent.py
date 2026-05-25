"""
PaperPilot Agent Core — Self-designed ReAct + Tool Use.

Compatible with OpenAI-compatible APIs (Kimi / Moonshot, OpenAI, etc.)

Architecture (inspired by SPD-RAG):
┌─────────────────────────────────────────────────────────────┐
│                    PaperPilotAgent                          │
│                    (Main Entry Point)                        │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │ Coordinator  │  │  Sub-Agents  │  │   Synthesizer    │  │
│  │ - Intent     │  │ (per-paper)  │  │ - Merge results  │  │
│  │   detection  │  │ - Retrieve   │  │ - Resolve        │  │
│  │ - Task       │  │ - Reason     │  │   conflicts      │  │
│  │   dispatch   │  │ - Extract    │  │ - Generate       │  │
│  └──────────────┘  └──────────────┘  │   answer         │  │
│                                       └──────────────────┘  │
└─────────────────────────────────────────────────────────────┘
"""

import json
from typing import Any, AsyncGenerator
from sqlalchemy.orm import Session
from openai import AsyncOpenAI
from app.config import get_settings
from app.core.tools import create_tool
from app.services.retriever import RetrieverService

settings = get_settings()

# Initialize OpenAI-compatible client (works with Kimi, OpenAI, etc.)
client = AsyncOpenAI(
    api_key=settings.OPENAI_API_KEY,
    base_url=settings.LLM_BASE_URL or None,
)


class PaperPilotAgent:
    """Main Agent orchestrating paper analysis tasks."""

    def __init__(self, db: Session):
        self.db = db
        self.model = settings.DEFAULT_LLM_MODEL
        self.retriever = RetrieverService(db)
        self.max_iterations = 5

    async def run(
        self,
        query: str,
        conversation: Any,
        history: list[Any],
    ) -> AsyncGenerator[dict[str, Any], None]:
        mode, paper_ids, refined_query = await self._coordinate(query, conversation)

        yield {
            "type": "thinking",
            "data": {
                "step": "coordination",
                "mode": mode,
                "paper_ids": paper_ids,
                "refined_query": refined_query,
            },
        }

        if mode == "single" and len(paper_ids) == 1:
            async for chunk in self._handle_single_paper(refined_query, paper_ids[0]):
                yield chunk
        elif mode == "compare":
            async for chunk in self._handle_comparison(refined_query, paper_ids):
                yield chunk
        elif mode == "synthesis":
            async for chunk in self._handle_synthesis(refined_query, paper_ids):
                yield chunk
        else:
            async for chunk in self._handle_single_paper(refined_query, paper_ids[0] if paper_ids else None):
                yield chunk

    # ═══════════════════════════════════════════════════════════════
    # Coordinator
    # ═══════════════════════════════════════════════════════════════

    async def _coordinate(self, query: str, conversation: Any) -> tuple[str, list[str], str]:
        paper_ids = conversation.paper_ids or []
        if conversation.paper_id and conversation.paper_id not in paper_ids:
            paper_ids = [conversation.paper_id]

        system_prompt = """You are a query analyzer for an academic paper analysis system.
Classify the intent into one of: "single", "compare", "synthesis".
Also refine the query for optimal retrieval.

Respond ONLY in JSON:
{
    "mode": "single|compare|synthesis",
    "refined_query": "improved search query",
    "reasoning": "brief"
}"""

        try:
            response = await client.chat.completions.create(
                model=self.model,
                max_tokens=500,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Query: {query}"},
                ],
            )
            content = response.choices[0].message.content or ""
            json_start = content.find("{")
            json_end = content.rfind("}")
            if json_start >= 0 and json_end > json_start:
                analysis = json.loads(content[json_start:json_end + 1])
                mode = analysis.get("mode", "single")
                refined_query = analysis.get("refined_query", query)
            else:
                mode = "single"
                refined_query = query
        except Exception:
            mode = "single"
            refined_query = query

        return mode, paper_ids, refined_query

    # ═══════════════════════════════════════════════════════════════
    # Mode Handlers
    # ═══════════════════════════════════════════════════════════════

    async def _handle_single_paper(
        self, query: str, paper_id: str | None
    ) -> AsyncGenerator[dict[str, Any], None]:
        if not paper_id:
            yield {"type": "content", "text": "Please upload a paper first."}
            return

        context = {"query": query, "paper_id": paper_id, "observations": [], "citations": []}

        for iteration in range(self.max_iterations):
            thought = await self._think(context, iteration)
            yield {"type": "thinking", "data": {"step": f"think_{iteration}", "thought": thought}}

            action = await self._decide_action(thought, context)

            if action["type"] == "answer":
                async for chunk in self._generate_answer_with_citations(context):
                    yield chunk
                break

            elif action["type"] == "tool":
                tool_name = action["tool_name"]
                tool_params = action["parameters"]
                tool = create_tool(tool_name, self.db)
                observation = tool.execute(**tool_params)
                context["observations"].append(observation)

                if "results" in observation:
                    for result in observation["results"]:
                        citation = self._extract_citation(result)
                        if citation:
                            context["citations"].append(citation)
                            yield {"type": "citation", "data": citation}

                yield {"type": "thinking", "data": {"step": f"observe_{iteration}", "observation": observation}}

        yield {"type": "usage", "input_tokens": 0, "output_tokens": 0}

    async def _handle_comparison(
        self, query: str, paper_ids: list[str]
    ) -> AsyncGenerator[dict[str, Any], None]:
        if len(paper_ids) < 2:
            async for chunk in self._handle_single_paper(query, paper_ids[0] if paper_ids else None):
                yield chunk
            return

        yield {"type": "thinking", "data": {"step": "comparison_start", "paper_count": len(paper_ids)}}

        sub_agent_results = []
        for paper_id in paper_ids:
            sub_agent = PaperSubAgent(self.db, paper_id)
            result = sub_agent.analyze_for_comparison(query)
            sub_agent_results.append({"paper_id": paper_id, "findings": result})
            yield {"type": "thinking", "data": {"step": "sub_agent_complete", "paper_id": paper_id}}

        synthesizer = Synthesizer(self.model)
        async for chunk in synthesizer.generate_comparison(query, sub_agent_results):
            yield chunk

    async def _handle_synthesis(
        self, query: str, paper_ids: list[str]
    ) -> AsyncGenerator[dict[str, Any], None]:
        yield {"type": "thinking", "data": {"step": "synthesis_start", "paper_count": len(paper_ids)}}

        summaries = []
        for paper_id in paper_ids:
            sub_agent = PaperSubAgent(self.db, paper_id)
            summary = sub_agent.summarize()
            summaries.append({"paper_id": paper_id, "summary": summary})

        synthesizer = Synthesizer(self.model)
        async for chunk in synthesizer.generate_literature_review(query, summaries):
            yield chunk

    # ═══════════════════════════════════════════════════════════════
    # ReAct Core
    # ═══════════════════════════════════════════════════════════════

    async def _think(self, context: dict, iteration: int) -> str:
        query = context["query"]
        observations = context["observations"]

        system_prompt = f"""You are an academic paper analysis assistant in iteration {iteration + 1}.
Available tools: paper_retriever, cross_paper_retriever, comparison_tool, synthesis_tool.
Query: "{query}"
Observations so far: {json.dumps(observations, indent=2)[:2000]}
Decide: need more info (use tool) or can answer directly? Think concisely."""

        try:
            response = await client.chat.completions.create(
                model=self.model,
                max_tokens=1000,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": query},
                ],
            )
            return response.choices[0].message.content or ""
        except Exception as e:
            return f"Error in thinking: {str(e)}"

    async def _decide_action(self, thought: str, context: dict) -> dict[str, Any]:
        query = context["query"]

        system_prompt = f"""Based on reasoning, decide next action.
Reasoning: {thought}
Respond ONLY in JSON:
{{
    "type": "tool|answer",
    "tool_name": "paper_retriever|cross_paper_retriever|comparison_tool|synthesis_tool",
    "parameters": {{"query": "...", "paper_id": "..."}},
    "reasoning": "why"
}}"""

        try:
            response = await client.chat.completions.create(
                model=self.model,
                max_tokens=500,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": query},
                ],
            )
            content = response.choices[0].message.content or ""
            json_start = content.find("{")
            json_end = content.rfind("}")
            if json_start >= 0 and json_end > json_start:
                return json.loads(content[json_start:json_end + 1])
        except Exception:
            pass

        return {"type": "answer", "tool_name": "", "parameters": {}}

    async def _generate_answer_with_citations(
        self, context: dict
    ) -> AsyncGenerator[dict[str, Any], None]:
        query = context["query"]
        observations = context["observations"]
        citations = context.get("citations", [])

        context_text = self._build_context_from_observations(observations)
        citation_instructions = "\n".join([
            f"[{i+1}] Page {c.get('page', '?')}, Section: {c.get('section', '?')}"
            for i, c in enumerate(citations)
        ])

        system_prompt = f"""You are an expert academic research assistant.
Guidelines:
1. Answer based ONLY on the provided context passages
2. Cite sources inline using [1], [2], etc.
3. Include page numbers when available
4. If uncertain, say so explicitly
5. Be concise but thorough

Context passages:
{context_text}

Citations:
{citation_instructions}"""

        try:
            response = await client.chat.completions.create(
                model=self.model,
                max_tokens=settings.MAX_TOKENS_PER_RESPONSE,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": query},
                ],
                stream=True,
            )

            async for chunk in response:
                text = chunk.choices[0].delta.content or ""
                if text:
                    yield {"type": "content", "text": text}

        except Exception as e:
            yield {"type": "content", "text": f"Error generating answer: {str(e)}"}

    # ═══════════════════════════════════════════════════════════════
    # Helpers
    # ═══════════════════════════════════════════════════════════════

    def _build_context_from_observations(self, observations: list[dict]) -> str:
        context_parts = []
        for obs in observations:
            if "results" in obs:
                for i, result in enumerate(obs["results"]):
                    content = result.get("content", "")
                    section = result.get("section_title", "Unknown")
                    page = result.get("page_number", "?")
                    context_parts.append(f"[Passage {i+1}] Section: {section}, Page: {page}\n{content}\n")
        return "\n".join(context_parts)

    def _extract_citation(self, result: dict) -> dict[str, Any] | None:
        if not result.get("content"):
            return None
        return {
            "chunk_id": result.get("id"),
            "paper_id": result.get("paper_id"),
            "page": result.get("page_number"),
            "section": result.get("section_title"),
            "section_path": result.get("section_path"),
            "confidence": result.get("confidence", 0),
            "content_preview": result.get("content", "")[:200],
        }

    def _detect_conflicts(self, sub_agent_results: list[dict]) -> list[dict]:
        return []


# ═══════════════════════════════════════════════════════════════════
# PaperSubAgent
# ═══════════════════════════════════════════════════════════════════

class PaperSubAgent:
    """Sub-Agent dedicated to a single paper."""

    def __init__(self, db: Session, paper_id: str):
        self.db = db
        self.paper_id = paper_id
        self.retriever = RetrieverService(db)
        self.model = settings.DEFAULT_LLM_MODEL

    def analyze_for_comparison(self, query: str) -> dict[str, Any]:
        results = self.retriever.search(query=query, paper_ids=[self.paper_id], top_k=5)
        context = "\n\n".join([r.get("content", "") for r in results])

        prompt = f"""Extract key findings related to: {query}
Content: {context[:4000]}
Respond in JSON:
{{
    "key_points": ["point 1"],
    "method_summary": "brief",
    "results_summary": "key numbers",
    "strengths": ["s1"],
    "limitations": ["l1"]
}}"""

        try:
            import asyncio
            response = asyncio.run(client.chat.completions.create(
                model=self.model,
                max_tokens=1000,
                messages=[{"role": "user", "content": prompt}],
            ))
            text = response.choices[0].message.content or ""
            json_start = text.find("{")
            json_end = text.rfind("}")
            if json_start >= 0:
                return json.loads(text[json_start:json_end + 1])
        except Exception:
            pass

        return {
            "key_points": [r.get("content", "")[:200] for r in results[:3]],
            "method_summary": "",
            "results_summary": "",
            "strengths": [],
            "limitations": [],
        }

    def summarize(self) -> dict[str, Any]:
        queries = ["abstract", "method", "experiment results", "conclusion"]
        all_results = []
        for query in queries:
            results = self.retriever.search(query=query, paper_ids=[self.paper_id], top_k=2)
            all_results.extend(results)

        context = "\n\n".join([r.get("content", "") for r in all_results])

        prompt = f"""Summarize this paper:
{context[:4000]}
Respond in JSON:
{{
    "title": "...",
    "problem": "...",
    "method": "...",
    "key_results": ["r1"],
    "contribution": "..."
}}"""

        try:
            import asyncio
            response = asyncio.run(client.chat.completions.create(
                model=self.model,
                max_tokens=800,
                messages=[{"role": "user", "content": prompt}],
            ))
            text = response.choices[0].message.content or ""
            json_start = text.find("{")
            json_end = text.rfind("}")
            if json_start >= 0:
                return json.loads(text[json_start:json_end + 1])
        except Exception:
            pass

        return {"title": "", "problem": "", "method": "", "key_results": [], "contribution": ""}


# ═══════════════════════════════════════════════════════════════════
# Synthesizer
# ═══════════════════════════════════════════════════════════════════

class Synthesizer:
    """Merge results from multiple Sub-Agents into coherent output."""

    def __init__(self, model: str):
        self.model = model

    async def generate_comparison(
        self, query: str, sub_agent_results: list[dict]
    ) -> AsyncGenerator[dict[str, Any], None]:
        comparison_context = "\n\n".join([
            f"Paper {r['paper_id']}:\n" + json.dumps(r['findings'], indent=2)
            for r in sub_agent_results
        ])

        system_prompt = f"""Compare these research papers:
{comparison_context}"""

        yield {"type": "thinking", "data": {"step": "synthesizing_comparison", "paper_count": len(sub_agent_results)}}

        try:
            response = await client.chat.completions.create(
                model=self.model,
                max_tokens=settings.MAX_TOKENS_PER_RESPONSE,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Compare on: {query}"},
                ],
                stream=True,
            )

            async for chunk in response:
                text = chunk.choices[0].delta.content or ""
                if text:
                    yield {"type": "content", "text": text}
        except Exception as e:
            yield {"type": "content", "text": f"Error in comparison: {str(e)}"}

    async def generate_literature_review(
        self, query: str, summaries: list[dict]
    ) -> AsyncGenerator[dict[str, Any], None]:
        review_context = "\n\n".join([
            f"Paper {s['paper_id']}:\n" + json.dumps(s['summary'], indent=2)
            for s in summaries
        ])

        system_prompt = f"""Write a literature review:
1. Introduction
2. Methods overview
3. Results comparison
4. Trends and gaps
5. Conclusion

{review_context}"""

        yield {"type": "thinking", "data": {"step": "synthesizing_review", "paper_count": len(summaries)}}

        try:
            response = await client.chat.completions.create(
                model=self.model,
                max_tokens=settings.MAX_TOKENS_PER_RESPONSE,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Review topic: {query}"},
                ],
                stream=True,
            )

            async for chunk in response:
                text = chunk.choices[0].delta.content or ""
                if text:
                    yield {"type": "content", "text": text}
        except Exception as e:
            yield {"type": "content", "text": f"Error in synthesis: {str(e)}"}
