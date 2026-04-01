"""Custom exception classes for the application."""

from typing import Any

from fastapi import HTTPException, Request, status
from fastapi.responses import JSONResponse


class AppException(Exception):
    """Base exception for application errors."""

    def __init__(
        self,
        message: str,
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
        details: Any = None,
    ) -> None:
        self.message = message
        self.status_code = status_code
        self.details = details
        super().__init__(self.message)


class NotFoundException(AppException):
    """Exception for resource not found errors."""

    def __init__(self, resource: str, identifier: Any = None) -> None:
        message = f"{resource} not found"
        if identifier:
            message = f"{resource} with id '{identifier}' not found"
        super().__init__(message, status.HTTP_404_NOT_FOUND)


class BadRequestException(AppException):
    """Exception for bad request errors."""

    def __init__(self, message: str, details: Any = None) -> None:
        super().__init__(message, status.HTTP_400_BAD_REQUEST, details)


class UnauthorizedException(AppException):
    """Exception for unauthorized access errors."""

    def __init__(self, message: str = "Unauthorized") -> None:
        super().__init__(message, status.HTTP_401_UNAUTHORIZED)


class ForbiddenException(AppException):
    """Exception for forbidden access errors."""

    def __init__(self, message: str = "Forbidden") -> None:
        super().__init__(message, status.HTTP_403_FORBIDDEN)


class ConflictException(AppException):
    """Exception for conflict errors."""

    def __init__(self, message: str, details: Any = None) -> None:
        super().__init__(message, status.HTTP_409_CONFLICT, details)


class ValidationException(AppException):
    """Exception for validation errors."""

    def __init__(self, message: str, details: Any = None) -> None:
        super().__init__(message, status.HTTP_422_UNPROCESSABLE_ENTITY, details)


class FileUploadException(AppException):
    """Exception for file upload errors."""

    def __init__(self, message: str) -> None:
        super().__init__(message, status.HTTP_400_BAD_REQUEST)


class ExternalServiceException(AppException):
    """Exception for external service errors."""

    def __init__(
        self,
        service: str,
        message: str = "External service error",
    ) -> None:
        super().__init__(
            f"{service}: {message}",
            status.HTTP_503_SERVICE_UNAVAILABLE,
        )


class RAGException(AppException):
    """Exception for RAG pipeline errors."""

    def __init__(self, message: str, details: Any = None) -> None:
        super().__init__(message, status.HTTP_500_INTERNAL_SERVER_ERROR, details)


async def app_exception_handler(
    request: Request,
    exc: AppException,
) -> JSONResponse:
    """Handler for AppException."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "message": exc.message,
                "details": exc.details,
            }
        },
    )


async def http_exception_handler(
    request: Request,
    exc: HTTPException,
) -> JSONResponse:
    """Handler for HTTPException."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "message": exc.detail,
                "details": None,
            }
        },
    )
