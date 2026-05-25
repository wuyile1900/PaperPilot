"""
Tool definitions for PaperPilot Agent.

Each tool is a callable that the Agent can invoke via Function Calling.
Tools are self-describing with JSON schemas for LLM compatibility.
"""

from abc import ABC, abstractmethod
from typing import Any
from sqlalchemy.orm import Session
from app.services.retriever import RetrieverService
from app.config import get_settings

settings = get_settings()


class Tool(ABC):
    """Base class for all tools."""

    name: str = ""
    description: str = ""
    parameters: dict[str, Any] = {}

    def __init__(self, db: Session):
        self.db = db
        self.retriever = RetrieverService(db)

    @abstractmethod
    def execute(self, **kwargs) -> dict[str, Any]:
        """Execute the tool and return results."""
        pass

    def get_schema(self) -> dict[str, Any]:
        """Return JSON schema for Function Calling."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": self.parameters,
                    "required": [k for k, v in self.parameters.items() if v.get("required", False)],
                },
            },
        }


class PaperRetrieverTool(Tool):
    """Retrieve relevant content from a single paper."""

    name = "paper_retriever"
    description = "Search for relevant passages in a specific paper to answer questions about its content, methods, or experiments."
    parameters = {
        "paper_id": {
            "type": "string",
            "description": "The ID of the paper to search in",
            "required": True,
        },
        "query": {
            "type": "string",
            "description": "The search query, rephrased to find relevant content",
            "required": True,
        },
        "top_k": {
            "type": "integer",
            "description": "Number of passages to retrieve (default: 5)",
            "required": False,
        },
    }

    def execute(self, paper_id: str, query: str, top_k: int = 5) -> dict[str, Any]:
        results = self.retriever.search(
            query=query,
            paper_ids=[paper_id],
            top_k=top_k,
        )

        enriched_results = []
        for result in results:
            context_chunks = self.retriever.get_context_with_neighbors(
                result["id"], expand=1
            )
            enriched_results.append({
                **result,
                "context_chunks": context_chunks,
            })

        return {
            "tool": self.name,
            "query": query,
            "paper_id": paper_id,
            "results": enriched_results,
            "result_count": len(enriched_results),
        }


class CrossPaperRetrieverTool(Tool):
    """Retrieve content across multiple papers."""

    name = "cross_paper_retriever"
    description = "Search for relevant passages across multiple papers simultaneously. Use when the question involves multiple papers or asks for a broad survey."
    parameters = {
        "paper_ids": {
            "type": "array",
            "items": {"type": "string"},
            "description": "List of paper IDs to search across",
            "required": True,
        },
        "query": {
            "type": "string",
            "description": "The search query",
            "required": True,
        },
        "top_k_per_paper": {
            "type": "integer",
            "description": "Number of passages per paper (default: 3)",
            "required": False,
        },
    }

    def execute(self, paper_ids: list[str], query: str, top_k_per_paper: int = 3) -> dict[str, Any]:
        all_results = []
        for paper_id in paper_ids:
            results = self.retriever.search(
                query=query,
                paper_ids=[paper_id],
                top_k=top_k_per_paper,
            )
            for r in results:
                r["source_paper_id"] = paper_id
            all_results.extend(results)

        all_results.sort(key=lambda x: x.get("confidence", 0), reverse=True)

        return {
            "tool": self.name,
            "query": query,
            "paper_ids": paper_ids,
            "results": all_results,
            "result_count": len(all_results),
        }


class ComparisonTool(Tool):
    """Compare methods or experiments across multiple papers."""

    name = "comparison_tool"
    description = "Extract and compare specific aspects (methods, experiments, results) across multiple papers. Use when the user asks 'how do X and Y compare' or 'what are the differences'."
    parameters = {
        "paper_ids": {
            "type": "array",
            "items": {"type": "string"},
            "description": "List of paper IDs to compare",
            "required": True,
        },
        "comparison_target": {
            "type": "string",
            "description": "What to compare: 'method', 'experiment', 'results', 'architecture', 'dataset', or a specific aspect",
            "required": True,
        },
    }

    def execute(self, paper_ids: list[str], comparison_target: str) -> dict[str, Any]:
        query_templates = {
            "method": ["method approach architecture design", "how does it work", "proposed method"],
            "experiment": ["experimental setup", "implementation details", "training procedure"],
            "results": ["results performance accuracy", "quantitative results", "comparison with baselines"],
            "dataset": ["dataset used", "evaluation dataset", "benchmark"],
        }

        queries = query_templates.get(comparison_target.lower(), [comparison_target])

        paper_findings = {}
        for paper_id in paper_ids:
            findings = []
            for query in queries:
                results = self.retriever.search(
                    query=query,
                    paper_ids=[paper_id],
                    top_k=3,
                )
                findings.extend(results)
            paper_findings[paper_id] = findings

        return {
            "tool": self.name,
            "paper_ids": paper_ids,
            "comparison_target": comparison_target,
            "paper_findings": paper_findings,
        }


class SynthesisTool(Tool):
    """Generate a literature review or synthesis from multiple papers."""

    name = "synthesis_tool"
    description = "Synthesize findings from multiple papers into a structured literature review. Use when the user asks for a survey, overview, or summary of a topic."
    parameters = {
        "paper_ids": {
            "type": "array",
            "items": {"type": "string"},
            "description": "List of paper IDs to synthesize",
            "required": True,
        },
        "synthesis_type": {
            "type": "string",
            "description": "Type of synthesis: 'overview', 'methods_survey', 'results_comparison', 'trend_analysis'",
            "required": True,
        },
    }

    def execute(self, paper_ids: list[str], synthesis_type: str) -> dict[str, Any]:
        queries = {
            "overview": ["abstract summary contribution", "main contribution"],
            "methods_survey": ["method approach", "proposed method architecture"],
            "results_comparison": ["results performance", "accuracy mIoU"],
            "trend_analysis": ["improvement over previous", "novel contribution"],
        }

        search_queries = queries.get(synthesis_type.lower(), queries["overview"])

        all_results = []
        for paper_id in paper_ids:
            for query in search_queries:
                results = self.retriever.search(
                    query=query,
                    paper_ids=[paper_id],
                    top_k=2,
                )
                for r in results:
                    r["source_paper_id"] = paper_id
                all_results.extend(results)

        return {
            "tool": self.name,
            "paper_ids": paper_ids,
            "synthesis_type": synthesis_type,
            "results": all_results,
            "result_count": len(all_results),
        }


class ExportTool(Tool):
    """Export analysis results to structured formats."""

    name = "export_tool"
    description = "Format the current analysis into a structured report. Use when the user wants to download or save the results."
    parameters = {
        "format": {
            "type": "string",
            "description": "Export format: 'markdown', 'json', 'bibtex'",
            "required": True,
        },
        "content": {
            "type": "string",
            "description": "The content to export",
            "required": True,
        },
    }

    def execute(self, format: str, content: str) -> dict[str, Any]:
        if format == "markdown":
            exported = f"# PaperPilot Analysis\n\n{content}\n"
        elif format == "json":
            import json
            exported = json.dumps({"analysis": content}, indent=2)
        elif format == "bibtex":
            exported = f"% BibTeX entries generated by PaperPilot\n\n{content}"
        else:
            exported = content

        return {
            "tool": self.name,
            "format": format,
            "exported_content": exported,
        }


# Tool registry
TOOL_REGISTRY: dict[str, type[Tool]] = {
    "paper_retriever": PaperRetrieverTool,
    "cross_paper_retriever": CrossPaperRetrieverTool,
    "comparison_tool": ComparisonTool,
    "synthesis_tool": SynthesisTool,
    "export_tool": ExportTool,
}


def get_tool_schemas() -> list[dict[str, Any]]:
    """Get all tool schemas for Function Calling."""
    schemas = []
    for tool_class in TOOL_REGISTRY.values():
        instance = tool_class.__new__(tool_class)
        schemas.append(instance.get_schema())
    return schemas


def create_tool(name: str, db: Session) -> Tool:
    """Factory function to create a tool instance."""
    if name not in TOOL_REGISTRY:
        raise ValueError(f"Unknown tool: {name}")
    return TOOL_REGISTRY[name](db)
