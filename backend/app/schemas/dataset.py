"""Dataset schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class DatasetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    original_filename: str
    file_type: str
    size_bytes: int
    row_count: int
    column_count: int
    status: str
    is_demo: bool
    description: str
    created_at: datetime
    updated_at: datetime


class DatasetUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=255)
    description: str | None = None


class PreviewResponse(BaseModel):
    columns: list[str]
    rows: list[dict[str, Any]]
    page: int
    page_size: int
    total_rows: int
    total_pages: int
