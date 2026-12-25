import logging

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

logger = logging.getLogger("smartlogi")


class SmartLogiException(Exception):
    """Base application exception for SmartLogi business errors."""

    def __init__(self, message: str, status_code: int = status.HTTP_400_BAD_REQUEST):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class NotFoundException(SmartLogiException):
    """Raised when a requested resource does not exist."""

    def __init__(self, message: str = "Resource not found"):
        super().__init__(message, status_code=status.HTTP_404_NOT_FOUND)


class DuplicateResourceException(SmartLogiException):
    """Raised when a unique constraint would be violated."""

    def __init__(self, message: str = "Resource already exists"):
        super().__init__(message, status_code=status.HTTP_409_CONFLICT)


class ConflictException(SmartLogiException):
    """Raised when an operation conflicts with existing related records."""

    def __init__(self, message: str = "Operation conflicts with existing records"):
        super().__init__(message, status_code=status.HTTP_409_CONFLICT)


class InvalidStatusTransitionException(SmartLogiException):
    """Raised when a parcel status transition violates the lifecycle rules."""

    def __init__(self, message: str = "Invalid parcel status transition"):
        super().__init__(message, status_code=status.HTTP_422_UNPROCESSABLE_CONTENT)


class DriverZoneMismatchException(SmartLogiException):
    """Raised when assigning a driver whose zone differs from the parcel's zone."""

    def __init__(self, message: str = "Driver does not belong to the parcel's delivery zone"):
        super().__init__(message, status_code=status.HTTP_422_UNPROCESSABLE_CONTENT)


class MissingDeliveryProofException(SmartLogiException):
    """Raised when attempting to mark a parcel delivered without delivery proof."""

    def __init__(self, message: str = "Delivery proof is required to mark parcel as delivered"):
        super().__init__(message, status_code=status.HTTP_422_UNPROCESSABLE_CONTENT)


class ChatbotServiceException(SmartLogiException):
    """Raised when the external LLM chatbot service is unavailable or returns an error."""

    def __init__(
        self,
        message: str = "Chatbot service error",
        status_code: int = status.HTTP_503_SERVICE_UNAVAILABLE,
    ):
        super().__init__(message, status_code=status_code)


class UnauthorizedException(SmartLogiException):
    """Raised when authentication is missing, invalid, or expired."""

    def __init__(self, message: str = "Could not validate credentials"):
        super().__init__(message, status_code=status.HTTP_401_UNAUTHORIZED)


class ForbiddenException(SmartLogiException):
    """Raised when an authenticated user lacks required permissions."""

    def __init__(self, message: str = "Not enough permissions"):
        super().__init__(message, status_code=status.HTTP_403_FORBIDDEN)


def register_exception_handlers(app: FastAPI) -> None:
    """Register global exception handlers on the FastAPI application."""

    @app.exception_handler(SmartLogiException)
    async def smartlogi_exception_handler(
        request: Request, exc: SmartLogiException
    ) -> JSONResponse:
        logger.warning(
            "Business error on %s %s: %s",
            request.method,
            request.url.path,
            exc.message,
        )
        headers = (
            {"WWW-Authenticate": "Bearer"}
            if exc.status_code == status.HTTP_401_UNAUTHORIZED
            else None
        )
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message},
            headers=headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        logger.warning("Validation error on %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={"detail": exc.errors()},
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        logger.exception("Unhandled error on %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Internal server error"},
        )
