"""Error handling middleware and utilities."""

import uuid
from typing import Callable

from fastapi import Request, status
from starlette.middleware.base import BaseHTTPMiddleware
from fastapi.responses import JSONResponse
from starlette.types import ASGIApp

from app.backend.schemas import ErrorResponse
from app.backend.utils.exceptions import FashionAPIException
from app.backend.utils.logger import ContextualLogger, logger


class ErrorHandlerMiddleware(BaseHTTPMiddleware):
    """
    Global error handler middleware.
    
    Catches exceptions, logs them with context, and returns
    standardized error responses.
    """
    
    async def dispatch(self, request: Request, call_next: Callable) -> any:
        """Process request and handle errors."""
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id

        contextual_logger = ContextualLogger(logger, {
            "request_id": request_id,
            "method": request.method,
            "path": request.url.path,
        })

        try:
            response = await call_next(request)
            return response
        except FashionAPIException as e:
            contextual_logger.error(
                f"Application error: {e.message}",
                error_code=e.error_code,
                status_code=e.status_code
            )
            error_response = ErrorResponse(
                error_code=e.error_code,
                message=e.message,
                status_code=e.status_code,
                details=e.details
            )
            return JSONResponse(
                status_code=e.status_code,
                content=error_response.model_dump()
            )
        except Exception as e:
            contextual_logger.error(
                f"Unexpected error: {str(e)}",
                error_type=type(e).__name__
            )
            error_response = ErrorResponse(
                error_code="INTERNAL_SERVER_ERROR",
                message="An unexpected error occurred",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                details={"request_id": request_id}
            )
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content=error_response.model_dump()
            )


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Log incoming requests and response details."""
    
    async def dispatch(self, request: Request, call_next: Callable) -> any:
        """Log request and response information."""
        request_id = getattr(request.state, "request_id", str(uuid.uuid4()))

        contextual_logger = ContextualLogger(logger, {
            "request_id": request_id,
            "method": request.method,
            "path": request.url.path,
            "query_params": dict(request.query_params),
        })

        contextual_logger.info("Request started")

        response = await call_next(request)

        contextual_logger.info(
            "Request completed",
            status_code=response.status_code,
        )

        return response
