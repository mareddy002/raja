"""Application configuration management using Pydantic Settings."""

from pathlib import Path
from typing import Optional

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings from environment variables or .env file."""

    # Application
    APP_NAME: str = "Atelier AI - Fashion Classifier API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"

    # Paths
    BASE_DIR: Path = Path(__file__).parent.parent.parent.parent  # FashonWeb root
    DATA_DIR: Path = BASE_DIR / "data"
    IMAGES_DIR: Path = BASE_DIR / "images"
    DATABASE_URL: str = f"sqlite:///{BASE_DIR}/fashion.db"

    # LLM Provider Configuration
    LLM_PROVIDER: str = "openai"  # Options: "openai", "ollama", "demo"
    
    # OpenAI Configuration
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    OPENAI_MAX_TOKENS: int = 800
    
    # Ollama Configuration
    OLLAMA_API_URL: str = "http://localhost:11434"  # Default Ollama server URL
    OLLAMA_MODEL: str = "llava"  # Vision-capable local model
    OLLAMA_MAX_TOKENS: int = 800
    
    # Demo Mode
    DEMO_MODE: bool = True  # Use mock data when provider unavailable

    # Image Upload
    ALLOWED_IMAGE_EXTENSIONS: set = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
    MAX_IMAGE_SIZE_MB: int = 20
    MAX_IMAGE_SIZE_BYTES: int = 20 * 1024 * 1024

    # Database
    DB_POOL_SIZE: int = 5
    DB_MAX_OVERFLOW: int = 10
    DB_POOL_RECYCLE_SECONDS: int = 3600

    # Pagination & Limits
    DEFAULT_PAGE_SIZE: int = 100
    MAX_PAGE_SIZE: int = 500
    DEFAULT_OFFSET: int = 0

    # API Configuration
    CORS_ORIGINS: list = ["*"]
    CORS_METHODS: list = ["*"]
    CORS_HEADERS: list = ["*"]

    # Frontend paths
    FRONTEND_DIR: Path = BASE_DIR / "app" / "frontend"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True

    def ensure_directories(self) -> None:
        """Create necessary directories if they don't exist."""
        self.IMAGES_DIR.mkdir(parents=True, exist_ok=True)
        self.DATA_DIR.mkdir(parents=True, exist_ok=True)


# Global settings instance
settings = Settings()
