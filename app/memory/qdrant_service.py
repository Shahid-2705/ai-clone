from uuid import uuid4

from qdrant_client import QdrantClient
from qdrant_client import models as qmodels

from app.core.config import Settings
from app.models.schemas import MemoryRecord


class QdrantService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.client = (
            QdrantClient(path=settings.qdrant_path)
            if settings.qdrant_path
            else QdrantClient(url=settings.qdrant_url)
        )

    def ensure_collection(self) -> None:
        try:
            existing = self.client.get_collections().collections
            names = {collection.name for collection in existing}

            if self.settings.qdrant_collection not in names:
                self.client.create_collection(
                    collection_name=self.settings.qdrant_collection,
                    vectors_config=qmodels.VectorParams(
                        size=self.settings.embedding_dim,
                        distance=qmodels.Distance.COSINE,
                    ),
                )
                return

            info = self.client.get_collection(collection_name=self.settings.qdrant_collection)
            vector_config = info.config.params.vectors
            if isinstance(vector_config, qmodels.VectorParams):
                size = vector_config.size
                if size != self.settings.embedding_dim:
                    raise ValueError(
                        "Qdrant collection vector size mismatch: "
                        f"expected {self.settings.embedding_dim}, found {size}. "
                        "Use a fresh collection name or recreate the collection."
                    )
        except Exception as exc:
            raise RuntimeError(
                "Failed to initialize Qdrant collection. Ensure Qdrant is running."
            ) from exc

    def add_memory(
        self,
        namespace: str,
        text: str,
        vector: list[float],
        metadata: dict,
    ) -> MemoryRecord:
        point_id = str(uuid4())
        payload = {"namespace": namespace, "text": text, "metadata": metadata}

        try:
            self.client.upsert(
                collection_name=self.settings.qdrant_collection,
                wait=True,
                points=[
                    qmodels.PointStruct(
                        id=point_id,
                        vector=vector,
                        payload=payload,
                    )
                ],
            )
        except Exception as exc:
            raise RuntimeError("Failed to store memory in Qdrant.") from exc

        return MemoryRecord(
            id=point_id,
            namespace=namespace,
            text=text,
            metadata=metadata,
        )

    def search_memories(
        self,
        namespace: str,
        query_vector: list[float],
        limit: int,
    ) -> list[MemoryRecord]:
        try:
            result = self.client.search(
                collection_name=self.settings.qdrant_collection,
                query_vector=query_vector,
                limit=limit,
                with_payload=True,
                query_filter=qmodels.Filter(
                    must=[
                        qmodels.FieldCondition(
                            key="namespace",
                            match=qmodels.MatchValue(value=namespace),
                        )
                    ]
                ),
            )
        except Exception as exc:
            raise RuntimeError("Failed to search memory from Qdrant.") from exc

        return [
            MemoryRecord(
                id=str(point.id),
                namespace=point.payload.get("namespace", namespace),
                text=point.payload.get("text", ""),
                score=float(point.score) if point.score is not None else None,
                metadata=point.payload.get("metadata", {}),
            )
            for point in result
        ]
