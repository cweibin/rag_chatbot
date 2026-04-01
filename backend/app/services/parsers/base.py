"""Base parser interface and data classes."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ParsedDocument:
    """Represents a parsed document with content and metadata."""

    content: str
    metadata: dict[str, Any] = field(default_factory=dict)
    pages: list[dict[str, Any]] | None = None

    def __post_init__(self) -> None:
        """Validate parsed document."""
        if not self.content:
            raise ValueError("Document content cannot be empty")


@dataclass
class PageContent:
    """Represents a single page in a document."""

    page_number: int
    content: str
    metadata: dict[str, Any] = field(default_factory=dict)


class BaseParser(ABC):
    """Abstract base class for document parsers."""

    @abstractmethod
    async def parse(self, file_path_or_bytes: str | bytes) -> ParsedDocument:
        """
        Parse a document and extract its content.

        Args:
            file_path_or_bytes: Either a file path (str) or file content (bytes)

        Returns:
            ParsedDocument with extracted content and metadata

        Raises:
            FileNotFoundError: If file path doesn't exist
            ValueError: If content is invalid or cannot be parsed
        """
        pass

    @property
    @abstractmethod
    def supported_extensions(self) -> list[str]:
        """Return list of supported file extensions."""
        pass

    def supports(self, file_type: str) -> bool:
        """
        Check if this parser supports the given file type.

        Args:
            file_type: File extension to check

        Returns:
            True if supported, False otherwise
        """
        return file_type.lower() in self.supported_extensions
