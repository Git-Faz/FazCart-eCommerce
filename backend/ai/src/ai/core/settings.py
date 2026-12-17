from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env.ai",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "FazCart AI"
    environment: str = "development"
    openai_api_key: SecretStr | None = None
    openai_chat_model: str = "gpt-6-luna"
    openai_embedding_model: str = "text-embedding-3-small"
    ai_database_url: str = "postgresql://postgres:change-me@localhost:5432/ecommerce"
    ai_semantic_similarity_cutoff: float = Field(default=0.25, ge=-1, le=1)
    internal_api_token: SecretStr | None = None
    database_connect_timeout_seconds: float = 5.0
    max_sync_products: int = 50_000
    catalogue_page_size: int = 100


@lru_cache
def get_settings() -> Settings:
    return Settings()
