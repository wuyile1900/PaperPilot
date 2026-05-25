"""
PDF Parsing Service using Marker for high-quality academic paper parsing.
Extracts structured content: title, authors, abstract, section hierarchy, and text.
"""

import os
import re
from typing import Any


class PDFParserService:
    """Parse academic PDFs into structured data using Marker."""

    def __init__(self):
        self.marker_available = self._check_marker()

    def _check_marker(self) -> bool:
        """Check if marker-pdf is installed."""
        try:
            import marker
            return True
        except ImportError:
            return False

    def parse(self, file_path: str) -> dict[str, Any]:
        """
        Parse a PDF file and return structured data.
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"PDF not found: {file_path}")

        # Try Marker first (best quality for academic papers)
        if self.marker_available:
            try:
                return self._parse_with_marker(file_path)
            except Exception as e:
                print(f"Marker parsing failed, falling back to PyMuPDF: {e}")

        # Fallback to PyMuPDF
        return self._parse_with_pymupdf(file_path)

    def _parse_with_marker(self, file_path: str) -> dict[str, Any]:
        """Parse using marker-pdf (best for academic papers with formulas/tables)."""
        from marker.convert import convert_single_pdf
        from marker.models import load_all_models

        # Load models (cached after first call)
        model_lst = load_all_models()
        full_text, images, out_meta = convert_single_pdf(file_path, model_lst)

        # Extract metadata
        title = out_meta.get("title", "")
        authors = out_meta.get("authors", [])
        if isinstance(authors, str):
            authors = [a.strip() for a in authors.split(",") if a.strip()]

        # Build section tree from Marker output
        sections = self._extract_sections_from_marker(full_text)
        section_tree = self._build_section_tree(sections)

        # Extract abstract
        abstract = self._extract_abstract(full_text)

        return {
            "title": title,
            "authors": authors,
            "abstract": abstract,
            "keywords": [],
            "sections": sections,
            "section_tree": section_tree,
            "total_pages": out_meta.get("pages", 0),
            "raw_text": full_text,
        }

    def _parse_with_pymupdf(self, file_path: str) -> dict[str, Any]:
        """Parse using PyMuPDF (lightweight fallback)."""
        import fitz  # PyMuPDF

        doc = fitz.open(file_path)
        total_pages = len(doc)  # Get page count BEFORE closing
        full_text = ""
        sections = []

        for page_num in range(total_pages):
            page = doc[page_num]
            text = page.get_text()
            full_text += f"\n\n--- Page {page_num + 1} ---\n\n{text}"

            # Extract sections based on heading patterns
            page_sections = self._extract_sections_from_text(text, page_num + 1)
            sections.extend(page_sections)

        doc.close()

        # Try to extract title from first page
        title = self._extract_title_heuristic(full_text)
        abstract = self._extract_abstract(full_text)
        section_tree = self._build_section_tree(sections)

        return {
            "title": title,
            "authors": [],
            "abstract": abstract,
            "keywords": [],
            "sections": sections,
            "section_tree": section_tree,
            "total_pages": total_pages,
            "raw_text": full_text,
        }

    def _extract_sections_from_marker(self, full_text: str) -> list[dict]:
        """Extract sections from Marker markdown output."""
        sections = []
        lines = full_text.split("\n")
        current_section = None

        for line in lines:
            # Match markdown headers
            h1_match = re.match(r"^# (.+)$", line)
            h2_match = re.match(r"^## (.+)$", line)
            h3_match = re.match(r"^### (.+)$", line)

            if h1_match:
                if current_section:
                    sections.append(current_section)
                current_section = {
                    "level": 1,
                    "title": h1_match.group(1).strip(),
                    "content": "",
                    "page": None,
                }
            elif h2_match and current_section:
                sections.append(current_section)
                current_section = {
                    "level": 2,
                    "title": h2_match.group(1).strip(),
                    "content": "",
                    "page": None,
                }
            elif h3_match and current_section:
                sections.append(current_section)
                current_section = {
                    "level": 3,
                    "title": h3_match.group(1).strip(),
                    "content": "",
                    "page": None,
                }
            elif current_section:
                current_section["content"] += line + "\n"

        if current_section:
            sections.append(current_section)

        return sections

    def _extract_sections_from_text(self, text: str, page_num: int) -> list[dict]:
        """Extract sections using heuristic heading detection."""
        sections = []
        lines = text.split("\n")
        current_section = None

        # Common section patterns in academic papers
        section_patterns = [
            r"^\s*(\d+)\.\s+(.+)$",  # "1. Introduction"
            r"^\s*(\d+)\.(\d+)\s+(.+)$",  # "3.1 Method"
            r"^\s*(Abstract|Introduction|Related Work|Method|Methods|Experiments?|Results?|Discussion|Conclusion|References?)\s*$",
            r"^\s*([A-Z][A-Z\s]{3,})\s*$",  # All-caps headers
        ]

        for line in lines:
            is_header = False
            level = 0
            title = ""

            for pattern in section_patterns:
                match = re.match(pattern, line, re.IGNORECASE)
                if match:
                    is_header = True
                    if len(match.groups()) == 2:
                        level = 1
                        title = match.group(2).strip()
                    elif len(match.groups()) == 3:
                        level = 2
                        title = match.group(3).strip()
                    else:
                        level = 1
                        title = match.group(1).strip()
                    break

            if is_header:
                if current_section:
                    sections.append(current_section)
                current_section = {
                    "level": level,
                    "title": title,
                    "content": "",
                    "page": page_num,
                }
            elif current_section:
                current_section["content"] += line + "\n"

        if current_section:
            sections.append(current_section)

        return sections

    def _build_section_tree(self, sections: list[dict]) -> dict:
        """Build hierarchical section tree for Algorithm Highlight 1."""
        tree = {"title": "root", "level": 0, "children": []}
        stack = [tree]

        for section in sections:
            node = {
                "title": section["title"],
                "level": section["level"],
                "children": [],
            }

            # Find parent
            while len(stack) > 1 and stack[-1]["level"] >= section["level"]:
                stack.pop()

            stack[-1]["children"].append(node)
            stack.append(node)

        return tree

    def _extract_abstract(self, text: str) -> str:
        """Extract abstract from paper text."""
        patterns = [
            r"Abstract[\s:]*(.+?)(?=\n\s*(?:1\.\s+|Introduction|Keywords|I\.\s+INTRODUCTION))",
            r"ABSTRACT[\s:]*(.+?)(?=\n\s*(?:1\.\s+|Introduction|KEYWORDS|I\.\s+INTRODUCTION))",
        ]

        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
            if match:
                abstract = match.group(1).strip()
                # Clean up
                abstract = re.sub(r"\s+", " ", abstract)
                return abstract[:2000]  # Limit length

        return ""

    def _extract_title_heuristic(self, text: str) -> str:
        """Extract title using heuristics."""
        lines = text.strip().split("\n")
        for line in lines[:30]:  # Check first 30 lines
            line = line.strip()
            # Title is usually a medium-length line at the top
            if 20 <= len(line) <= 200 and not line.startswith("(") and not line.isdigit():
                # Avoid author names and affiliations
                if not re.search(r"@|university|institute|department|lab", line, re.IGNORECASE):
                    return line
        return ""
