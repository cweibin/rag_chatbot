"""Markdown document parser."""

import logging
import re
from typing import Any

from app.services.parsers.base import BaseParser, ParsedDocument

logger = logging.getLogger(__name__)


class MDParser(BaseParser):
    """Parser for Markdown documents."""

    @property
    def supported_extensions(self) -> list[str]:
        """Return supported file extensions."""
        return [".md", ".markdown"]

    async def parse(self, file_path_or_bytes: str | bytes) -> ParsedDocument:
        """
        Parse a Markdown document.

        Args:
            file_path_or_bytes: Either a file path (str) or file content (bytes)

        Returns:
            ParsedDocument with extracted text and structure information

        Raises:
            FileNotFoundError: If file path doesn't exist
            ValueError: If content is invalid or empty
        """
        try:
            if isinstance(file_path_or_bytes, str):
                with open(file_path_or_bytes, "r", encoding="utf-8") as f:
                    content = f.read()
                file_name = file_path_or_bytes.split("/")[-1]
            else:
                content = file_path_or_bytes.decode("utf-8")
                file_name = "uploaded.md"

            # Clean and validate content
            content = self._clean_text(content)

            if not content.strip():
                raise ValueError("Markdown document is empty")

            # Extract structure information
            structure = self._extract_structure(content)

            # Extract plain text (for embedding purposes, we keep the markdown
            # format since it provides semantic structure)
            plain_text = self._extract_plain_text(content)

            return ParsedDocument(
                content=content,  # Keep original markdown for better chunking
                metadata={
                    "file_name": file_name,
                    "char_count": len(content),
                    "line_count": len(content.split("\n")),
                    "plain_text_char_count": len(plain_text),
                    **structure,
                    "encoding": "utf-8",
                },
            )

        except FileNotFoundError:
            raise
        except UnicodeDecodeError as e:
            logger.error(f"Encoding error parsing markdown: {e}")
            raise ValueError(f"Failed to decode markdown document: {e}") from e
        except Exception as e:
            logger.error(f"Error parsing markdown: {e}")
            raise ValueError(f"Failed to parse markdown document: {e}") from e

    def _clean_text(self, text: str) -> str:
        """Clean markdown text content."""
        # Remove BOM if present
        if text.startswith("\ufeff"):
            text = text[1:]

        # Normalize line endings
        text = text.replace("\r\n", "\n").replace("\r", "\n")

        return text

    def _extract_structure(self, content: str) -> dict[str, Any]:
        """Extract document structure from markdown."""
        headings: list[dict[str, Any]] = []
        code_blocks: list[dict[str, str]] = []
        links: list[str] = []
        images: list[str] = []

        lines = content.split("\n")

        for i, line in enumerate(lines):
            # Extract headings
            heading_match = re.match(r"^(#{1,6})\s+(.+)$", line)
            if heading_match:
                level = len(heading_match.group(1))
                text = heading_match.group(2).strip()
                headings.append(
                    {
                        "level": level,
                        "text": text,
                        "line": i + 1,
                    }
                )

            # Extract code blocks (markers only, not content)
            if line.strip().startswith("```"):
                lang_match = re.match(r"```(\w*)", line.strip())
                if lang_match:
                    code_blocks.append(
                        {
                            "language": lang_match.group(1) or "unknown",
                            "start_line": i + 1,
                        }
                    )

        # Extract all links
        link_pattern = r"\[([^\]]+)\]\(([^)]+)\)"
        for match in re.finditer(link_pattern, content):
            links.append(match.group(2))

        # Extract all images
        image_pattern = r"!\[([^\]]*)\]\(([^)]+)\)"
        for match in re.finditer(image_pattern, content):
            images.append(match.group(2))

        return {
            "heading_count": len(headings),
            "headings": headings[:20],  # Limit to first 20 headings
            "code_block_count": len(code_blocks),
            "link_count": len(links),
            "image_count": len(images),
        }

    def _extract_plain_text(self, content: str) -> str:
        """Extract plain text from markdown (for reference)."""
        text = content

        # Remove code blocks
        text = re.sub(r"```[\s\S]*?```", "", text)

        # Remove inline code
        text = re.sub(r"`[^`]+`", "", text)

        # Remove images
        text = re.sub(r"!\[[^\]]*\]\([^)]+\)", "", text)

        # Remove links but keep text
        text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)

        # Remove heading markers
        text = re.sub(r"^#{1,6}\s+", "", text, flags=re.MULTILINE)

        # Remove emphasis markers
        text = re.sub(r"[*_]{1,3}([^*_]+)[*_]{1,3}", r"\1", text)

        # Remove horizontal rules
        text = re.sub(r"^[-*_]{3,}$", "", text, flags=re.MULTILINE)

        # Remove blockquotes
        text = re.sub(r"^>\s*", "", text, flags=re.MULTILINE)

        # Remove list markers
        text = re.sub(r"^\s*[-*+]\s+", "", text, flags=re.MULTILINE)
        text = re.sub(r"^\s*\d+\.\s+", "", text, flags=re.MULTILINE)

        # Clean up whitespace
        text = re.sub(r"\n{3,}", "\n\n", text)

        return text.strip()
