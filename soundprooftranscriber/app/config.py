# app/config.py
import os
from dataclasses import dataclass


@dataclass
class Config:
    """Application configuration from environment variables."""
    
    DEBUG: bool = False
    HOST: str = "0.0.0.0"
    PORT: int = 5000
    LOG_LEVEL: str = "INFO"
    CORS_ORIGINS: str = "http://localhost:3000"
    UPLOAD_MAX_MB: int = 50
    TEMP_DIR: str = "/tmp"
    VERSION: str = "1.0.0"
    
    @classmethod
    def from_env(cls) -> "Config":
        """Load configuration from environment variables."""
        return cls(
            DEBUG=os.getenv("DEBUG", "false").lower() == "true",
            HOST=os.getenv("HOST", "0.0.0.0"),
            PORT=int(os.getenv("PORT", "5000")),
            LOG_LEVEL=os.getenv("LOG_LEVEL", "INFO"),
            CORS_ORIGINS=os.getenv("CORS_ORIGINS", "http://localhost:3000"),
            UPLOAD_MAX_MB=int(os.getenv("UPLOAD_MAX_MB", "50")),
            TEMP_DIR=os.getenv("TEMP_DIR", "/tmp"),
            VERSION=os.getenv("VERSION", "1.0.0"),
        )


def get_config() -> Config:
    """Get the current configuration."""
    return Config.from_env()
