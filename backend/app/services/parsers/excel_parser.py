"""Excel document parser using openpyxl."""

import logging
from typing import Any

from openpyxl import load_workbook

from app.services.parsers.base import BaseParser, ParsedDocument

logger = logging.getLogger(__name__)


class ExcelParser(BaseParser):
    """Parser for Excel documents (.xlsx, .xls) using openpyxl library."""

    @property
    def supported_extensions(self) -> list[str]:
        """Return supported file extensions."""
        return [".xlsx", ".xls"]

    async def parse(self, file_path_or_bytes: str | bytes) -> ParsedDocument:
        """
        Parse an Excel document and extract text content.

        Args:
            file_path_or_bytes: Either a file path (str) or file content (bytes)

        Returns:
            ParsedDocument with extracted text from all sheets

        Raises:
            FileNotFoundError: If file path doesn't exist
            ValueError: If document is invalid or cannot be read
        """
        try:
            if isinstance(file_path_or_bytes, str):
                workbook = load_workbook(file_path_or_bytes, data_only=True)
                file_name = file_path_or_bytes.split("/")[-1]
            else:
                import io

                workbook = load_workbook(io.BytesIO(file_path_or_bytes), data_only=True)
                file_name = "uploaded.xlsx"

            # Extract metadata
            metadata = self._extract_metadata(workbook, file_name)

            # Extract text from all sheets
            sheets_content: list[str] = []

            for sheet_name in workbook.sheetnames:
                sheet = workbook[sheet_name]
                sheet_text = self._extract_sheet_content(sheet)

                if sheet_text.strip():
                    sheets_content.append(f"## Sheet: {sheet_name}\n\n{sheet_text}")

            # Combine all content
            full_content = "\n\n---\n\n".join(sheets_content)

            if not full_content.strip():
                raise ValueError("Excel document appears to be empty")

            return ParsedDocument(
                content=full_content,
                metadata={
                    **metadata,
                    "sheet_count": len(workbook.sheetnames),
                    "char_count": len(full_content),
                },
            )

        except FileNotFoundError:
            raise
        except Exception as e:
            logger.error(f"Error parsing Excel: {e}")
            raise ValueError(f"Failed to parse Excel document: {e}") from e

    def _extract_metadata(self, workbook, file_name: str) -> dict[str, Any]:
        """Extract metadata from Excel document."""
        metadata: dict[str, Any] = {
            "file_name": file_name,
            "sheet_names": workbook.sheetnames,
        }

        # Extract document properties if available
        if workbook.properties:
            props = workbook.properties
            if props.title:
                metadata["title"] = props.title
            if props.creator:
                metadata["creator"] = props.creator
            if props.subject:
                metadata["subject"] = props.subject
            if props.keywords:
                metadata["keywords"] = props.keywords
            if props.created:
                metadata["created"] = props.created.isoformat()
            if props.modified:
                metadata["modified"] = props.modified.isoformat()

        return metadata

    def _extract_sheet_content(self, sheet) -> str:
        """Extract text content from a single sheet."""
        rows_data: list[str] = []

        # Get the actual used range
        max_row = sheet.max_row
        max_col = sheet.max_column

        # First, check if there are headers
        headers: list[str] = []
        header_row = None

        # Try to detect header row (first non-empty row)
        for row_idx in range(1, min(max_row + 1, 6)):  # Check first 5 rows
            row_values = []
            for col_idx in range(1, max_col + 1):
                cell = sheet.cell(row=row_idx, column=col_idx)
                value = self._get_cell_value(cell)
                row_values.append(value)

            # Check if this row looks like a header
            if any(row_values) and all(v is not None and not str(v).isdigit() for v in row_values if v):
                headers = [str(v).strip() if v else f"Column{i}" for i, v in enumerate(row_values, 1)]
                header_row = row_idx
                break

        # If no headers detected, create generic ones
        if not headers:
            headers = [f"Column{i}" for i in range(1, max_col + 1)]

        # Extract data rows
        start_row = (header_row + 1) if header_row else 1

        for row_idx in range(start_row, max_row + 1):
            row_values = []
            for col_idx in range(1, max_col + 1):
                cell = sheet.cell(row=row_idx, column=col_idx)
                value = self._get_cell_value(cell)
                row_values.append(value)

            # Skip completely empty rows
            if not any(row_values):
                continue

            # Format row with headers
            row_parts = []
            for header, value in zip(headers, row_values):
                if value is not None:
                    row_parts.append(f"{header}: {value}")

            if row_parts:
                rows_data.append(" | ".join(row_parts))

        return "\n".join(rows_data)

    def _get_cell_value(self, cell) -> Any:
        """Get cell value with proper type handling."""
        value = cell.value

        if value is None:
            return None

        # Handle datetime
        if hasattr(value, 'isoformat'):
            return value.isoformat()

        # Handle numbers
        if isinstance(value, float):
            # Format float to avoid unnecessary decimal places
            if value == int(value):
                return int(value)
            return round(value, 4)

        return str(value).strip()
