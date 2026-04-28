"""Custom exception classes for the Fashion API."""


class FashionAPIException(Exception):
    """Base exception for all Fashion API errors."""

    def __init__(
        self,
        message: str,
        error_code: str = "INTERNAL_ERROR",
        status_code: int = 500,
        details: dict = None
    ):
        self.message = message
        self.error_code = error_code
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)


class ValidationError(FashionAPIException):
    """Raised when input validation fails."""

    def __init__(self, message: str, details: dict = None):
        super().__init__(
            message=message,
            error_code="VALIDATION_ERROR",
            status_code=400,
            details=details
        )


class ImageProcessingError(FashionAPIException):
    """Raised when image processing or validation fails."""

    def __init__(self, message: str, details: dict = None):
        super().__init__(
            message=message,
            error_code="IMAGE_PROCESSING_ERROR",
            status_code=400,
            details=details
        )


class ClassificationError(FashionAPIException):
    """Raised when AI classification fails."""

    def __init__(self, message: str, details: dict = None):
        super().__init__(
            message=message,
            error_code="CLASSIFICATION_ERROR",
            status_code=500,
            details=details
        )


class NotFoundError(FashionAPIException):
    """Raised when a resource is not found."""

    def __init__(self, resource_type: str, resource_id: str):
        super().__init__(
            message=f"{resource_type} with ID {resource_id} not found",
            error_code="NOT_FOUND",
            status_code=404,
            details={"resource_type": resource_type, "id": resource_id}
        )


class DatabaseError(FashionAPIException):
    """Raised when database operations fail."""

    def __init__(self, message: str, details: dict = None):
        super().__init__(
            message=message,
            error_code="DATABASE_ERROR",
            status_code=500,
            details=details
        )


class UnauthorizedError(FashionAPIException):
    """Raised when authentication/authorization fails."""

    def __init__(self, message: str = "Unauthorized"):
        super().__init__(
            message=message,
            error_code="UNAUTHORIZED",
            status_code=401
        )
