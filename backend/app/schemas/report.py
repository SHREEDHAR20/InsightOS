"""Report schemas."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ReportRequest(BaseModel):
    dataset_id: str
    report_type: str = "pdf"  # pdf / excel / csv
    title: str | None = None


class ReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    dataset_id: str
    title: str
    report_type: str
    size_bytes: int
    created_at: datetime
