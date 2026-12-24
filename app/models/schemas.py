from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class Role(str, Enum):
    CEO = "CEO"
    ADVISOR = "Advisor"
    CASUAL = "Casual"
    INVESTOR = "Investor"


class RiskLevel(str, Enum):
    GOOD = "GOOD"
    RISKY = "RISKY"
    BAD = "BAD"


class ChatRequest(BaseModel):
    user_id: str = Field(min_length=1, max_length=128)
    role: Role
    message: str = Field(min_length=1, max_length=4000)
    namespace: str | None = Field(default=None, max_length=256)
    max_retrieval: int = Field(default=7, ge=1, le=7)


class MemoryAddRequest(BaseModel):
    namespace: str = Field(min_length=3, max_length=256)
    text: str = Field(min_length=1, max_length=4000)
    metadata: dict[str, Any] = Field(default_factory=dict)


class MemoryRecord(BaseModel):
    id: str
    namespace: str
    text: str
    score: float | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class MemorySearchResponse(BaseModel):
    namespace: str
    query: str
    matches: list[MemoryRecord]


class ChatResponse(BaseModel):
    role: Role
    risk: RiskLevel
    namespace: str
    response: str
    retrieved_memories: list[MemoryRecord] = Field(default_factory=list)
