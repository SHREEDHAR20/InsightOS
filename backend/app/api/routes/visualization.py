"""Visualization routes."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import get_owned_dataset
from app.models import Dataset
from app.schemas import ChartRequest
from app.services import datasets as dataset_service
from app.services import visualization

router = APIRouter(prefix="/datasets", tags=["visualization"])


@router.get("/{dataset_id}/charts/suggest")
def suggest(dataset: Dataset = Depends(get_owned_dataset)) -> dict:
    df = dataset_service.load_frame(dataset)
    return {"suggestions": visualization.suggest_charts(df)}


@router.post("/{dataset_id}/charts/build")
def build(dataset: Dataset = Depends(get_owned_dataset),
          payload: ChartRequest = None) -> dict:
    df = dataset_service.load_frame(dataset)
    spec = payload.model_dump()
    spec["filters"] = [f.model_dump() for f in payload.filters]
    return visualization.build_chart(df, spec)
