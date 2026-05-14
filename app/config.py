"""Application configuration loaded from environment variables."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from .env file."""

    DATABASE_URL: str = "sqlite+aiosqlite:///./test.db"
    FIREBASE_CREDENTIALS_PATH: str = "./firebase-credentials.json"
    SERVER_TIME_TOLERANCE_MINUTES: int = 5
    ENVIRONMENT: str = "development"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
