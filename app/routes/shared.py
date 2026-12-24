from functools import lru_cache

from app.core.config import get_settings
from app.memory.embedding_service import EmbeddingService
from app.memory.qdrant_service import QdrantService
from app.memory.retrieval_service import RetrievalService
from app.services.chat_service import ChatService
from app.services.ollama_service import OllamaService


@lru_cache(maxsize=1)
def get_qdrant_service() -> QdrantService:
    settings = get_settings()
    service = QdrantService(settings)
    service.ensure_collection()
    return service


@lru_cache(maxsize=1)
def get_embedding_service() -> EmbeddingService:
    settings = get_settings()
    return EmbeddingService(dimension=settings.embedding_dim)


@lru_cache(maxsize=1)
def get_retrieval_service() -> RetrievalService:
    return RetrievalService(
        embedder=get_embedding_service(),
        qdrant=get_qdrant_service(),
    )


@lru_cache(maxsize=1)
def get_ollama_service() -> OllamaService:
    settings = get_settings()
    return OllamaService(settings=settings)


@lru_cache(maxsize=1)
def get_chat_service() -> ChatService:
    settings = get_settings()
    return ChatService(
        settings=settings,
        retrieval=get_retrieval_service(),
        ollama=get_ollama_service(),
    )

