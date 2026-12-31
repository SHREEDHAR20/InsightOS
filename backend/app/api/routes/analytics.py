"""Analytics routes (numerical, categorical, time-series, relationships, KPIs, ML)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_owned_dataset
from app.database.session import get_db
from app.models import Dataset
from app.schemas import AggregateRequest, TimeSeriesRequest
from app.services import analytics, ml, query_engine
from app.services import datasets as dataset_service

router = APIRouter(prefix="/datasets", tags=["analytics"])


@router.get("/{dataset_id}/analytics")
def full_analytics(dataset: Dataset = Depends(get_owned_dataset)) -> dict:
    df = dataset_service.load_frame(dataset)
    return analytics.full_analytics(df)


@router.get("/{dataset_id}/analytics/numeric")
def numeric(dataset: Dataset = Depends(get_owned_dataset),
            column: str = Query(...)) -> dict:
    return analytics.numeric_summary(dataset_service.load_frame(dataset), column)


@router.get("/{dataset_id}/analytics/categorical")
def categorical(dataset: Dataset = Depends(get_owned_dataset),
                column: str = Query(...),
                top_n: int = Query(default=15)) -> dict:
    return analytics.categorical_summary(dataset_service.load_frame(dataset), column, top_n)


@router.post("/{dataset_id}/analytics/timeseries")
def timeseries(dataset: Dataset = Depends(get_owned_dataset),
               payload: TimeSeriesRequest = None) -> dict:
    df = dataset_service.load_frame(dataset)
    filters = [f.model_dump() for f in payload.filters]
    return query_engine.execute_plan(
        df,
        {"operation": "timeseries",
         "params": {"date_column": payload.date_column, "metric": payload.metric,
                    "freq": payload.freq, "agg": payload.agg, "filters": filters}},
    )


@router.post("/{dataset_id}/analytics/aggregate")
def aggregate(dataset: Dataset = Depends(get_owned_dataset),
              payload: AggregateRequest = None) -> dict:
    df = dataset_service.load_frame(dataset)
    filters = [f.model_dump() for f in payload.filters]
    return query_engine.execute_plan(
        df,
        {"operation": "aggregate",
         "params": {"group_by": payload.group_by, "metric": payload.metric,
                    "agg": payload.agg, "top_n": payload.top_n, "filters": filters}},
    )


@router.get("/{dataset_id}/analytics/correlation")
def correlation(dataset: Dataset = Depends(get_owned_dataset)) -> dict:
    return analytics.correlation_matrix(dataset_service.load_frame(dataset))


@router.get("/{dataset_id}/insights")
def insights(dataset: Dataset = Depends(get_owned_dataset)) -> dict:
    return ml.advanced_insights(dataset_service.load_frame(dataset))


@router.post("/{dataset_id}/analytics/anomalies")
def anomalies(dataset: Dataset = Depends(get_owned_dataset),
              contamination: float = Query(default=0.05, gt=0, lt=0.5)) -> dict:
    return ml.detect_anomalies(dataset_service.load_frame(dataset), contamination=contamination)


@router.post("/{dataset_id}/analytics/segments")
def segments(dataset: Dataset = Depends(get_owned_dataset),
             n_clusters: int = Query(default=4, ge=2, le=10)) -> dict:
    return ml.segment(dataset_service.load_frame(dataset), n_clusters=n_clusters)


@router.post("/{dataset_id}/analytics/trend")
def trend(dataset: Dataset = Depends(get_owned_dataset),
          freq: str = Query(default="M")) -> dict:
    return ml.trend_analysis(dataset_service.load_frame(dataset), freq=freq)
