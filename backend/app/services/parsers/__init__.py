"""Document parsers module."""

from app.services.parsers.base import BaseParser, ParsedDocument
from app.services.parsers.pdf_parser import PDFParser
from app.services.parsers.docx_parser import DOCXParser
from app.services.parsers.txt_parser import TXTParser
from app.services.parsers.md_parser import MDParser
from app.services.parsers.excel_parser import ExcelParser

__all__ = [
    "BaseParser",
    "ParsedDocument",
    "PDFParser",
    "DOCXParser",
    "TXTParser",
    "MDParser",
    "ExcelParser",
    "get_parser",
]


def get_parser(file_type: str) -> BaseParser:
    """
    Get appropriate parser for file type.

    Args:
        file_type: File extension (e.g., '.pdf', '.docx')

    Returns:
        Parser instance for the file type

    Raises:
        ValueError: If file type is not supported
    """
    parsers = {
        ".pdf": PDFParser(),
        ".docx": DOCXParser(),
        ".doc": DOCXParser(),  # Use DOCX parser for .doc files
        ".txt": TXTParser(),
        ".md": MDParser(),
        ".xlsx": ExcelParser(),
        ".xls": ExcelParser(),
    }

    file_type = file_type.lower()
    if file_type not in parsers:
        raise ValueError(f"Unsupported file type: {file_type}")

    return parsers[file_type]
