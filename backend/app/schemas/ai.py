"""Pydantic schemas for the optional Ollama local AI assistant (Sprint 12)."""

from pydantic import BaseModel, Field


class AIStatusResponse(BaseModel):
    enabled: bool
    reachable: bool
    base_url: str
    default_model: str
    models: list[str] = Field(default_factory=list)
    detail: str | None = None


class AIChatRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=4000)
    file_id: int | None = None
    model: str | None = Field(default=None, max_length=120)


class AISummarizeRequest(BaseModel):
    model: str | None = Field(default=None, max_length=120)


class AIResponse(BaseModel):
    answer: str
    model: str
    file_id: int | None = None
    file_name: str | None = None
    context_truncated: bool = False
    duration_ms: float
