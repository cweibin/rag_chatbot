"""Plain text document parser."""

import logging
from typing import Any

from app.services.parsers.base import BaseParser, ParsedDocument

logger = logging.getLogger(__name__)


class TXTParser(BaseParser):
    """Parser for plain text documents."""

    @property
    def supported_extensions(self) -> list[str]:
        """Return supported file extensions."""
        return [".txt"]

    async def parse(self, file_path_or_bytes: str | bytes) -> ParsedDocument:
        """
        Parse a plain text document.

        Args:
            file_path_or_bytes: Either a file path (str) or file content (bytes)

        Returns:
            ParsedDocument with extracted text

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
                # Try UTF-8 first, then fall back to other encodings
                content = self._decode_bytes(file_path_or_bytes)
                file_name = "uploaded.txt"

            # Clean and validate content
            content = self._clean_text(content)

            if not content.strip():
                raise ValueError("Text document is empty")

            return ParsedDocument(
                content=content,
                metadata={
                    "file_name": file_name,
                    "char_count": len(content),
                    "line_count": len(content.split("\n")),
                    "encoding": "utf-8",
                },
            )

        except FileNotFoundError:
            raise
        except UnicodeDecodeError as e:
            logger.error(f"Encoding error parsing text: {e}")
            raise ValueError(f"Failed to decode text document: {e}") from e
        except Exception as e:
            logger.error(f"Error parsing text: {e}")
            raise ValueError(f"Failed to parse text document: {e}") from e

    def _decode_bytes(self, data: bytes) -> str:
        """Try to decode bytes with multiple encodings."""
        encodings = ["utf-8", "utf-16", "gbk", "gb2312", "latin-1"]

        for encoding in encodings:
            try:
                return data.decode(encoding)
            except UnicodeDecodeError:
                continue

        # If all encodings fail, use utf-8 with error handling
        return data.decode("utf-8", errors="replace")

    def _clean_text(self, text: str) -> str:
        """Clean text content while preserving structure."""
        # Remove BOM if present
        if text.startswith("\ufeff"):
            text = text[1:]

        # Normalize line endings
        text = text.replace("\r\n", "\n").replace("\r", "\n")

        # Remove trailing whitespace from each line
        lines = [line.rstrip() for line in text.split("\n")]

        # Remove excessive blank lines (more than 2 consecutive)
        result: list[str] = []
        blank_count = 0

        for line in lines:
            if not line:
                blank_count += 1
                if blank_count <= 2:
                    result.append(line)
            else:
                blank_count = 0
                result.append(line)

        return "\n".join(result)
