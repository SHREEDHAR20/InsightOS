"""AI Copilot schemas."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    dataset_id: str
    question: str = Field(min_length=1, max_length=2000)
    conversation_id: int | None = None


class ChatResponse(BaseModel):
    conversation_id: int
    answer: str
    plan: dict[str, Any]
    result: dict[str, Any]
    chart: dict[str, Any] | None = None
    used_llm: bool = False
    reasoning: str = ""
