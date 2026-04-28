"""Fashion Classifier API - Main Application Module."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.backend.api import router as api_router
from app.backend.config import settings
from app.backend.database import init_db
from app.backend.middleware import ErrorHandlerMiddleware, RequestLoggingMiddleware
from app.backend.utils.logger import logger

# Initialize settings and create directories
settings.ensure_directories()

# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI-powered fashion garment classification and inspiration web app",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

# Add middleware (order matters - error handler should be first)
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(ErrorHandlerMiddleware)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_methods=settings.CORS_METHODS,
    allow_headers=settings.CORS_HEADERS,
)

# Mount static files
app.mount("/images", StaticFiles(directory=str(settings.IMAGES_DIR)), name="images")
app.mount("/static", StaticFiles(directory=str(settings.FRONTEND_DIR)), name="static")

# Include API routers
app.include_router(api_router)


@app.on_event("startup")
def startup_event():
    """Initialize database and application on startup."""
    logger.info("Application startup initialized")
    init_db()


@app.on_event("shutdown")
def shutdown_event():
    """Cleanup on shutdown."""
    logger.info("Application shutdown")


@app.get("/", tags=["root"])
def root():
    """Serve frontend index.html."""
    return FileResponse(str(settings.FRONTEND_DIR / "index.html"))
