"""
Structure-Aware Chunking Service (Algorithm Highlight 1).

Instead of fixed-size chunking that breaks method sections, this module:
1. Builds a section tree from parsed PDF structure
2. Chunks by semantic completeness (respects paragraph boundaries)
3. Maintains navigation links (prev/next/parent) for context retrieval
4. Assigns section type weights for retrieval scoring
"""

import uuid
from typing import Any
from app.config import get_settings

settings = get_settings()

# Section type weights for retrieval confidence scoring (Algorithm Highlight 2)
SECTION_WEIGHTS = {
    "abstract": 1.5,
    "method": 1.4,
    "methods": 1.4,
    "experiment": 1.3,
    "experiments": 1.3,
    "results": 1.3,
    "conclusion": 1.2,
    "introduction": 1.0,
    "related_work": 0.9,
    "background": 0.9,
    "other": 0.7,
}

# Keywords for section type classification
SECTION_KEYWORDS = {
    "abstract": ["abstract"],
    "method": ["method", "methods", "methodology", "approach", "architecture", "model"],
    "experiment": ["experiment", "experiments", "experimental", "evaluation", "evaluations", "benchmark"],
    "results": ["result", "results", "performance", "accuracy", "comparison"],
    "conclusion": ["conclusion", "conclusions", "future work", "limitations"],
    "introduction": ["introduction"],
    "related_work": ["related work", "related works", "background", "prior work", "literature"],
}


class StructureAwareChunker:
    """Chunk paper content with awareness of document structure."""

    def __init__(self, chunk_size: int = None, chunk_overlap: int = None):
        self.chunk_size = chunk_size or settings.CHUNK_SIZE
        self.chunk_overlap = chunk_overlap or settings.CHUNK_OVERLAP
        try:
            import tiktoken
            self.encoder = tiktoken.get_encoding("cl100k_base")
        except ImportError:
            self.encoder = None

    def _count_tokens(self, text: str) -> int:
        """Count tokens using tiktoken or approximate."""
        if self.encoder:
            return len(self.encoder.encode(text))
        # Approximate: 1 token ≈ 0.75 words
        return int(len(text.split()) / 0.75)

    def _classify_section_type(self, title: str) -> str:
        """Classify section type based on title keywords."""
        title_lower = title.lower()
        for section_type, keywords in SECTION_KEYWORDS.items():
            for keyword in keywords:
                if keyword in title_lower:
                    return section_type
        return "other"

    def chunk_paper(self, paper_id: str, parsed: dict[str, Any]) -> list[dict[str, Any]]:
        """
        Main entry: chunk parsed paper into structured chunks.

        Returns list of chunk dicts ready for embedding storage.
        """
        chunks = []
        sections = parsed.get("sections", [])
        raw_text = parsed.get("raw_text", "")

        # Build page map for citation tracing
        page_map = self._build_page_map(raw_text)

        prev_chunk_id = None

        for section_idx, section in enumerate(sections):
            section_title = section.get("title", "")
            section_content = section.get("content", "").strip()
            section_level = section.get("level", 1)
            section_type = self._classify_section_type(section_title)

            if not section_content:
                continue

            # Split section into semantic chunks
            semantic_chunks = self._split_semantically(
                section_content,
                max_tokens=self.chunk_size,
                overlap_tokens=self.chunk_overlap,
            )

            for chunk_idx, chunk_text in enumerate(semantic_chunks):
                chunk_id = str(uuid.uuid4())
                token_count = self._count_tokens(chunk_text)
                page_number = self._estimate_page(chunk_text, page_map)

                chunk = {
                    "id": chunk_id,
                    "paper_id": paper_id,
                    "section_path": self._build_section_path(sections, section_idx),
                    "section_type": section_type,
                    "section_title": section_title,
                    "content": chunk_text,
                    "content_type": "text",
                    "token_count": token_count,
                    "prev_chunk_id": prev_chunk_id,
                    "next_chunk_id": None,  # Will be set in post-processing
                    "parent_chunk_id": None,  # Will be set for sub-chunks
                    "page_number": page_number,
                    "paragraph_index": chunk_idx,
                    "section_weight": SECTION_WEIGHTS.get(section_type, 0.7),
                }

                # Link previous chunk
                if prev_chunk_id and chunks:
                    chunks[-1]["next_chunk_id"] = chunk_id

                chunks.append(chunk)
                prev_chunk_id = chunk_id

        # Post-process: set parent_chunk_id for sub-sections
        self._set_parent_chunks(chunks, sections)

        return chunks

    def _split_semantically(self, text: str, max_tokens: int, overlap_tokens: int) -> list[str]:
        """
        Split text into semantic chunks respecting paragraph boundaries.

        Unlike fixed-size chunking, this method:
        1. Prefers splitting at paragraph boundaries
        2. Never splits mid-sentence if possible
        3. Respects max_tokens limit
        """
        paragraphs = text.split("\n\n")
        paragraphs = [p.strip() for p in paragraphs if p.strip()]

        if not paragraphs:
            return [text]

        chunks = []
        current_chunk = ""
        current_tokens = 0

        for paragraph in paragraphs:
            para_tokens = self._count_tokens(paragraph)

            # If single paragraph exceeds max, split by sentences
            if para_tokens > max_tokens:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                    current_chunk = ""
                    current_tokens = 0

                sentences = self._split_into_sentences(paragraph)
                sentence_chunk = ""
                sentence_tokens = 0

                for sentence in sentences:
                    sent_tokens = self._count_tokens(sentence)
                    if sentence_tokens + sent_tokens > max_tokens and sentence_chunk:
                        chunks.append(sentence_chunk.strip())
                        # Carry over overlap
                        sentence_chunk = sentence
                        sentence_tokens = sent_tokens
                    else:
                        sentence_chunk += " " + sentence
                        sentence_tokens += sent_tokens

                if sentence_chunk:
                    chunks.append(sentence_chunk.strip())
                continue

            # Check if adding this paragraph exceeds limit
            if current_tokens + para_tokens > max_tokens and current_chunk:
                chunks.append(current_chunk.strip())
                # Start new chunk with overlap from previous
                overlap_text = self._get_overlap_text(current_chunk, overlap_tokens)
                current_chunk = overlap_text + "\n\n" + paragraph if overlap_text else paragraph
                current_tokens = self._count_tokens(current_chunk)
            else:
                if current_chunk:
                    current_chunk += "\n\n"
                current_chunk += paragraph
                current_tokens += para_tokens

        if current_chunk:
            chunks.append(current_chunk.strip())

        return chunks

    def _split_into_sentences(self, text: str) -> list[str]:
        """Split text into sentences."""
        import re
        # Handle common sentence endings
        sentences = re.split(r'(?<=[.!?])\s+', text)
        return [s.strip() for s in sentences if s.strip()]

    def _get_overlap_text(self, text: str, overlap_tokens: int) -> str:
        """Get overlap text from the end of previous chunk."""
        if not text:
            return ""

        words = text.split()
        overlap_words = int(overlap_tokens * 0.75)  # Approximate
        if len(words) <= overlap_words:
            return text

        overlap = " ".join(words[-overlap_words:])
        return overlap

    def _build_page_map(self, raw_text: str) -> dict[int, str]:
        """Build a map of page number to page content for page estimation."""
        import re
        pages = {}
        # Match page markers like "--- Page N ---"
        matches = list(re.finditer(r'---\s*Page\s*(\d+)\s*---', raw_text))

        for i, match in enumerate(matches):
            page_num = int(match.group(1))
            start = match.end()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(raw_text)
            pages[page_num] = raw_text[start:end]

        return pages

    def _estimate_page(self, chunk_text: str, page_map: dict[int, str]) -> int | None:
        """Estimate which page a chunk belongs to."""
        if not page_map:
            return None

        # Find the page that contains the most overlap with chunk text
        best_page = None
        best_overlap = 0

        # Use first sentence as signature
        first_sentence = chunk_text[:200] if chunk_text else ""

        for page_num, page_content in page_map.items():
            if first_sentence in page_content:
                return page_num

            # Approximate overlap
            overlap = len(set(chunk_text.split()) & set(page_content.split()))
            if overlap > best_overlap:
                best_overlap = overlap
                best_page = page_num

        return best_page

    def _build_section_path(self, sections: list[dict], current_idx: int) -> str:
        """Build section path like '3 > 3.1 > 3.1.2'."""
        if current_idx >= len(sections):
            return ""

        current = sections[current_idx]
        path = [current.get("title", "")]
        current_level = current.get("level", 1)

        # Walk backwards to find parents
        for i in range(current_idx - 1, -1, -1):
            section = sections[i]
            if section.get("level", 1) < current_level:
                path.insert(0, section.get("title", ""))
                current_level = section.get("level", 1)
                if current_level == 1:
                    break

        return " > ".join(path)

    def _set_parent_chunks(self, chunks: list[dict], sections: list[dict]):
        """Set parent_chunk_id for chunks based on section hierarchy."""
        if not chunks:
            return

        # Group chunks by section
        section_to_chunks = {}
        for chunk in chunks:
            section_title = chunk.get("section_title", "")
            if section_title not in section_to_chunks:
                section_to_chunks[section_title] = []
            section_to_chunks[section_title].append(chunk)

        # For each section, the first chunk is the "parent"
        for section_title, section_chunks in section_to_chunks.items():
            if len(section_chunks) > 1:
                parent_id = section_chunks[0]["id"]
                for chunk in section_chunks[1:]:
                    chunk["parent_chunk_id"] = parent_id
