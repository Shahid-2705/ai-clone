from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    app_name: str = "AI Clone"
    app_version: str = "1.0.0"
    host: str = "127.0.0.1"
    port: int = 8000

    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3:8b-instruct-q4_K_M"
    ollama_timeout_seconds: int = 90

    qdrant_url: str = "http://localhost:6333"
    qdrant_path: str | None = None
    qdrant_collection: str = "ai_clone_memory"
    embedding_dim: int = 768

    max_context_tokens: int = 4096
    max_retrieval: int = Field(default=7, ge=1, le=7)
    default_temperature: float = 0.3


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

