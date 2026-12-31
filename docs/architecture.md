# InsightOS — Architecture

This document describes the system design, the data lifecycle, and the safety
model that keeps AI output from ever being executed as code.

## 1. High-level components

```
┌──────────────────────────────────────────────────────────────────────────┐
│ Frontend (React + TypeScript + Vite + Tailwind + Recharts)                │
│  pages: Landing · Login/Register · Dashboard · Datasets · Workspace ·     │
│         Copilot · Reports · History                                       │
│  lib:   api.ts (Axios + JWT) · types.ts · format.ts                       │
└───────────────────────────────┬──────────────────────────────────────────┘
                                │  HTTP  /api/*   (Bearer JWT)
┌───────────────────────────────▼──────────────────────────────────────────┐
│ Backend (FastAPI)                                                         │
│  api/routes  auth · datasets · profiling · cleaning · analytics ·         │
│              visualization · ai · reports · history                       │
│  services    ingestion · profiling · cleaning · analytics ·               │
│              visualization · ml · query_engine · ai/{planner,copilot,llm} ·│
│              reports · storage · datasets                                 │
│  core        config (env-driven Settings) · security (JWT/PBKDF2) ·       │
│              errors · logging                                             │
│  models      SQLAlchemy 2 ORM (User, Dataset, DatasetActivity,            │
│              Conversation, Message, Report, CleaningRun …)                │
│  database    session / engine (SQLite local, PostgreSQL-compatible)       │
└───────────────────────────────┬──────────────────────────────────────────┘
                                │
                    RAW file ──▶ CLEANED parquet  (on disk)
                storage/uploads   storage/datasets
```

## 2. Data lifecycle (lineage)

1. **RAW** — the uploaded file is stored untouched under `storage/uploads/` and a
   parquet copy is written to `storage/datasets/<id>/raw.parquet`.
2. **CLEANED** — cleaning operations are applied to a **copy**, producing
   `current.parquet`. The raw copy is never overwritten (lineage preserved).
3. **PROFILED / ANALYSED** — profiling, analytics, visualisation and the copilot all
   read the *current* frame.

## 3. Service layer

| Service | Responsibility |
|---------|----------------|
| `ingestion` | Detect file type, read CSV/XLSX, persist raw + current parquet. |
| `profiling` | Structure, missingness, per-column stats, outliers, identifier/date detection, correlation, quality score + issues. |
| `cleaning` | Whitelisted, previewable transformations with a history log. |
| `analytics` | Role inference, KPIs, insights, numeric/categorical/time-series/correlation, anomalies, segments, trends. |
| `visualization` | `suggest_charts` (recommendations) and `build_chart` (chart-ready data). |
| `ml` | IsolationForest anomalies, KMeans segmentation, advanced insights. |
| `query_engine` | Whitelisted, validated execution of copilot plans over a frame. |
| `ai/*` | Plan → validate → execute (controlled) → narrate. |
| `reports` | PDF / Excel / CSV generation. |
| `storage` | Filesystem layout + safe path resolution (no traversal). |

## 4. The controlled query layer (AI safety model)

The copilot never executes AI-generated code or SQL. The flow is:

```
question ─▶ (planner) ─▶ structured Plan ─▶ validate ─▶ execute ─▶ narrate
             │ LLM or                       │ columns +     │ deterministic
             │ rule-based                   │ op whitelist  │ pandas ops
             ▼                              ▼               ▼
        {op, columns, filters, ...}   reject unknowns   numbers + rows
```

- **Planner** (`ai/planner.py`) returns a JSON plan constrained to a fixed schema.
  Two implementations: an OpenAI-compatible LLM planner (when a key is configured)
  and a deterministic **rule-based** planner (fallback).
- **Validation** rejects any operation or column that is not part of the whitelist /
  the dataset’s real schema.
- **Execution** runs only the vetted, deterministic Pandas operations.
- **Narration** turns the computed result into prose — the LLM may phrase the answer
  but cannot invent the numbers.

This design satisfies the requirement: *“NEVER execute arbitrary AI-generated
Python/SQL.”*

## 5. Configuration & security

- `app/core/config.py` — a Pydantic `BaseSettings` reading `INSIGHTOS_*` / `OPENAI_*`
  environment variables (with `AliasChoices`). Secrets are **never hardcoded**;
  dev defaults exist only so the app boots locally.
- Auth: PBKDF2-HMAC-SHA256 password hashing (stdlib) + JWT (HS256, PyJWT).
- Ownership checks: datasets are accessed through `get_owned_dataset`; a user can
  never read another user’s data.
- Path safety: `storage.resolve_relative` prevents directory traversal.

## 6. Persistence

- **Metadata / auth / history / conversations / reports:** SQLAlchemy models in a
  relational DB (SQLite by default; set `INSIGHTOS_DATABASE_URL` to PostgreSQL).
- **Tabular data:** parquet files on disk (raw/current per dataset under `storage/`).

## 7. Deployment

- **Local dev:** `uvicorn` (backend) + `vite` dev server (frontend), `/api` proxied.
- **Containerised:** `docker-compose.yml` builds the backend image and a multi-stage
  frontend image (Nginx serving the built SPA and proxying `/api` to the backend).
- Health endpoints: `/api/health` (backend), Nginx root (frontend).
