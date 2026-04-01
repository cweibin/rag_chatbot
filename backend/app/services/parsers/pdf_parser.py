"""PDF document parser using pypdf."""

import logging
from typing import Any

from pypdf import PdfReader

from app.services.parsers.base import BaseParser, PageContent, ParsedDocument

logger = logging.getLogger(__name__)


class PDFParser(BaseParser):
    """Parser for PDF documents using pypdf library."""

    @property
    def supported_extensions(self) -> list[str]:
        """Return supported file extensions."""
        return [".pdf"]

    async def parse(self, file_path_or_bytes: str | bytes) -> ParsedDocument:
        """
        Parse a PDF document and extract text content.

        Args:
            file_path_or_bytes: Either a file path (str) or file content (bytes)

        Returns:
            ParsedDocument with extracted text and page information

        Raises:
            FileNotFoundError: If file path doesn't exist
            ValueError: If PDF is invalid or cannot be read
        """
        try:
            if isinstance(file_path_or_bytes, str):
                reader = PdfReader(file_path_or_bytes)
                file_name = file_path_or_bytes.split("/")[-1]
            else:
                import io

                reader = PdfReader(io.BytesIO(file_path_or_bytes))
                file_name = "uploaded.pdf"

            # Extract metadata
            metadata = self._extract_metadata(reader, file_name)

            # Extract text from all pages
            pages: list[PageContent] = []
            all_text: list[str] = []

            for page_num, page in enumerate(reader.pages, start=1):
                page_text = page.extract_text() or ""
                page_text = self._clean_text(page_text)

                if page_text.strip():
                    pages.append(
                        PageContent(
                            page_number=page_num,
                            content=page_text,
                            metadata={"char_count": len(page_text)},
                        )
                    )
                    all_text.append(page_text)

            # Combine all text
            full_content = "\n\n".join(all_text)

            if not full_content.strip():
                raise ValueError("PDF document appears to be empty or contains no extractable text")

            # Convert pages to dict for serialization
            pages_data = [
                {
                    "page_number": p.page_number,
                    "content": p.content,
                    "metadata": p.metadata,
                }
                for p in pages
            ]

            return ParsedDocument(
                content=full_content,
                metadata={
                    **metadata,
                    "page_count": len(pages),
                    "char_count": len(full_content),
                },
                pages=pages_data,
            )

        except FileNotFoundError:
            raise
        except Exception as e:
            logger.error(f"Error parsing PDF: {e}")
            raise ValueError(f"Failed to parse PDF document: {e}") from e

    def _extract_metadata(self, reader: PdfReader, file_name: str) -> dict[str, Any]:
        """Extract metadata from PDF."""
        metadata: dict[str, Any] = {
            "file_name": file_name,
            "total_pages": len(reader.pages),
        }

        # Extract PDF metadata if available
        if reader.metadata:
            pdf_meta = reader.metadata
            if pdf_meta.title:
                metadata["title"] = pdf_meta.title
            if pdf_meta.author:
                metadata["author"] = pdf_meta.author
            if pdf_meta.subject:
                metadata["subject"] = pdf_meta.subject
            if pdf_meta.creator:
                metadata["creator"] = pdf_meta.creator
            if pdf_meta.producer:
                metadata["producer"] = pdf_meta.producer

        return metadata

    def _clean_text(self, text: str) -> str:
        """Clean extracted text."""
        # Remove excessive whitespace while preserving paragraph breaks
        lines = text.split("\n")
        cleaned_lines: list[str] = []

        for line in lines:
            # Remove leading/trailing whitespace
            line = line.strip()
            if line:
                cleaned_lines.append(line)

        return "\n".join(cleaned_lines)
