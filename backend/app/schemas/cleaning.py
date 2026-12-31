"""Cleaning schemas."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class CleaningOperationSpec(BaseModel):
    type: str
    params: dict[str, Any] = Field(default_factory=dict)


class CleaningRequest(BaseModel):
    operations: list[CleaningOperationSpec]
    apply: bool = True  # False -> dry run (preview only)


class CleaningPreviewResponse(BaseModel):
    before: dict[str, Any]
    after: dict[str, Any]
    operations: list[dict[str, Any]]
    diff: dict[str, Any]
