"""DOCX document parser using python-docx."""

import logging
from typing import Any

from docx import Document

from app.services.parsers.base import BaseParser, ParsedDocument

logger = logging.getLogger(__name__)


class DOCXParser(BaseParser):
    """Parser for DOCX documents using python-docx library."""

    @property
    def supported_extensions(self) -> list[str]:
        """Return supported file extensions."""
        return [".docx", ".doc"]

    async def parse(self, file_path_or_bytes: str | bytes) -> ParsedDocument:
        """
        Parse a DOCX document and extract text content.

        Args:
            file_path_or_bytes: Either a file path (str) or file content (bytes)

        Returns:
            ParsedDocument with extracted text

        Raises:
            FileNotFoundError: If file path doesn't exist
            ValueError: If document is invalid or cannot be read
        """
        try:
            if isinstance(file_path_or_bytes, str):
                document = Document(file_path_or_bytes)
                file_name = file_path_or_bytes.split("/")[-1]
            else:
                import io

                document = Document(io.BytesIO(file_path_or_bytes))
                file_name = "uploaded.docx"

            # Extract metadata
            metadata = self._extract_metadata(document, file_name)

            # Extract text from paragraphs
            paragraphs: list[str] = []
            for paragraph in document.paragraphs:
                text = paragraph.text.strip()
                if text:
                    paragraphs.append(text)

            # Extract text from tables
            table_texts = self._extract_tables(document)

            # Combine all content
            all_content: list[str] = []
            if paragraphs:
                all_content.append("\n\n".join(paragraphs))
            if table_texts:
                all_content.append("\n\n".join(table_texts))

            full_content = "\n\n---\n\n".join(all_content)

            if not full_content.strip():
                raise ValueError("Document appears to be empty")

            return ParsedDocument(
                content=full_content,
                metadata={
                    **metadata,
                    "paragraph_count": len(paragraphs),
                    "table_count": len(document.tables),
                    "char_count": len(full_content),
                },
            )

        except FileNotFoundError:
            raise
        except Exception as e:
            logger.error(f"Error parsing DOCX: {e}")
            raise ValueError(f"Failed to parse DOCX document: {e}") from e

    def _extract_metadata(self, document: Document, file_name: str) -> dict[str, Any]:
        """Extract metadata from DOCX document."""
        metadata: dict[str, Any] = {
            "file_name": file_name,
        }

        # Extract core properties if available
        if document.core_properties:
            props = document.core_properties
            if props.title:
                metadata["title"] = props.title
            if props.author:
                metadata["author"] = props.author
            if props.subject:
                metadata["subject"] = props.subject
            if props.keywords:
                metadata["keywords"] = props.keywords
            if props.created:
                metadata["created"] = props.created.isoformat()
            if props.modified:
                metadata["modified"] = props.modified.isoformat()

        return metadata

    def _extract_tables(self, document: Document) -> list[str]:
        """Extract text content from tables."""
        table_texts: list[str] = []

        for table in document.tables:
            rows: list[str] = []
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells]
                if any(cells):  # Only add non-empty rows
                    rows.append(" | ".join(cells))

            if rows:
                table_texts.append("\n".join(rows))

        return table_texts
