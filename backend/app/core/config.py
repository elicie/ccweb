from pydantic_settings import BaseSettings
from typing import List
import os

class Settings(BaseSettings):
    # Server Configuration
    PORT: int = 8000
    DEBUG: bool = True
    ALLOWED_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "http://localhost:13001",
        "http://127.0.0.1:13001"
    ]

    # Supabase Configuration (Primary Database)
    SUPABASE_URL: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""

    # AI Service Configuration (Optional - using local auth now)
    ANTHROPIC_API_KEY: str = ""
    OPENAI_API_KEY: str = ""

    # Docker Configuration
    CLAUDE_CONTAINER_IMAGE: str = "ai-cli-tools:latest"
    CODEX_CONTAINER_IMAGE: str = "ai-cli-tools:latest"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"  # Ignore extra environment variables

# Create settings instance
settings = Settings()