from app.memory.embedding_service import EmbeddingService
from app.memory.qdrant_service import QdrantService
from app.models.schemas import MemoryRecord


class RetrievalService:
    def __init__(self, embedder: EmbeddingService, qdrant: QdrantService) -> None:
        self.embedder = embedder
        self.qdrant = qdrant

    def add(self, namespace: str, text: str, metadata: dict) -> MemoryRecord:
        vector = self.embedder.embed(text)
        return self.qdrant.add_memory(
            namespace=namespace,
            text=text,
            vector=vector,
            metadata=metadata,
        )

    def search(self, namespace: str, query: str, limit: int) -> list[MemoryRecord]:
        vector = self.embedder.embed(query)
        return self.qdrant.search_memories(
            namespace=namespace,
            query_vector=vector,
            limit=limit,
        )

