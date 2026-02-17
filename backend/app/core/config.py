from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # App
    app_name: str = "DocuMind"
    environment: str = "development"
    debug: bool = True

    # Database
    database_url: str

    # Redis / Celery
    redis_url: str = "redis://redis:6379/0"

    # Auth
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24  # 24 hours

    # OpenAI
    openai_api_key: str
    embedding_model: str = "text-embedding-3-small"
    chat_model: str = "gpt-4o-mini"
    embedding_dimensions: int = 1536

    # RAG settings
    chunk_size: int = 800
    chunk_overlap: int = 150
    retrieval_top_k: int = 5

    # Upload
    max_upload_size_mb: int = 20
    upload_dir: str = "uploads"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()