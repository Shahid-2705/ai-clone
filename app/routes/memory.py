from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.memory.retrieval_service import RetrievalService
from app.models.schemas import MemoryAddRequest, MemoryRecord, MemorySearchResponse
from app.routes.shared import get_retrieval_service

router = APIRouter(prefix="/memory", tags=["memory"])


@router.post("/add", response_model=MemoryRecord)
def add_memory(
    payload: MemoryAddRequest,
    retrieval: RetrievalService = Depends(get_retrieval_service),
) -> MemoryRecord:
    try:
        return retrieval.add(
            namespace=payload.namespace,
            text=payload.text,
            metadata=payload.metadata,
        )
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc


@router.get("/search", response_model=MemorySearchResponse)
def search_memory(
    namespace: str = Query(..., min_length=3, max_length=256),
    query: str = Query(..., min_length=1, max_length=4000),
    limit: int = Query(5, ge=1, le=7),
    retrieval: RetrievalService = Depends(get_retrieval_service),
) -> MemorySearchResponse:
    try:
        matches = retrieval.search(namespace=namespace, query=query, limit=limit)
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    return MemorySearchResponse(namespace=namespace, query=query, matches=matches)
