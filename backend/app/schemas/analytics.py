"""Analytics / visualization schemas."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class FilterSpec(BaseModel):
    column: str
    op: str = "eq"
    value: Any = None


class AggregateRequest(BaseModel):
    group_by: str | None = None
    metric: str | None = None
    agg: str = "sum"
    top_n: int = 20
    filters: list[FilterSpec] = Field(default_factory=list)


class TimeSeriesRequest(BaseModel):
    date_column: str | None = None
    metric: str | None = None
    freq: str = "M"
    agg: str = "sum"
    filters: list[FilterSpec] = Field(default_factory=list)


class ChartRequest(BaseModel):
    chart_type: str = "bar"
    x: str | None = None
    y: str | None = None
    aggregation: str = "count"
    title: str | None = None
    top_n: int = 25
    filters: list[FilterSpec] = Field(default_factory=list)
