# InsightOS – Development Status

> AI-Powered Business Intelligence Copilot
> This file is the source of truth for resuming development.

## 1. Repository Audit (what already existed)

### Present at the start of this project
| Asset | Path | State |
|-------|------|-------|
| Raw data (3 CSV) | `data/raw/` | Present (legacy; DataCo sample CSVs) |
| Exploration notebook | `notebooks/01_data_exploration.ipynb` | complete |
| Ingestion notebook | `notebooks/02_pyspark_ingestion.ipynb` | complete |
| Quality notebook | `notebooks/03_data_quality_validation.ipynb` | complete |
| Analytics layer notebook | `notebooks/04_build_analytics_layer.ipynb` | complete |
| Business KPI notebook | `notebooks/05_business_Kpis.ipynb` | not finished |
| Backend (`backend/`) | — | empty at start |
| Frontend (`frontend/`) | — | empty at start |
| `README.md`, `.gitignore` | root | present but empty at start |

> The legacy DataCo supply-chain notebooks and `data/raw/` remain on disk but are
> **not part of the application**. The supply-chain dashboard, its backend service,
> the DataCo demo import, the `src/insightos_engine/` ETL package, the generated
> `data/processed/` + `data/analytics/` star schema and `sql/schema.sql` were
> **removed** at the user's request (treated as a separate project).

## 2. Architecture
- `backend/` – FastAPI + SQLAlchemy (SQLite local, PostgreSQL-compatible) modular services.
- `frontend/` – React + TypeScript + Vite + Tailwind + Recharts.
- AI: OpenAI-compatible LLM via env config; **all numbers computed deterministically**, LLM only plans + narrates. Fallback rule-based planner when no API key.
- Security: never execute AI-generated code/SQL. A whitelisted controlled query layer (`services/query_engine.py`) validates columns & operations.

## 3. Progress log
- [x] Repo audit
- [x] FastAPI backend (auth, datasets, profiling, cleaning, analytics, viz, AI, reports, history)
- [x] Tests (30 passing: auth, datasets, cleaning, analytics KPI math, AI, reports)
- [x] React frontend (React 18 + TS + Vite + Tailwind + Recharts; `tsc -b && vite build` clean)
- [x] Packaging & deployment (backend/frontend Dockerfiles, `docker-compose.yml`, `docs/architecture.md`, root `README.md`, `.gitignore`)
- [x] End-to-end runtime verification
- [x] Removed the supply-chain dashboard + DataCo demo/ETL per user request
- [x] Fixed upload 500 on datasets with mixed-type columns (e.g. `InvoiceNo` = `536365` / `C536379`): `write_parquet` now falls back to stringifying object columns Arrow can't infer

## 3.1 Deliverables checklist
- [x] Working web app (backend API + SPA): profiling / cleaning / KPI engines
- [x] Visualisations, AI copilot (controlled query layer), ML insights
- [x] Reports (PDF/Excel/CSV), auth, DB, tests
- [x] Docker, README, architecture docs, `.env.example`, deployment instructions
- [x] End-to-end runtime verification (backend + frontend together)

## 3.2 Known notes / limitations
- Frontend build warns about a >500 kB chunk (Recharts) — cosmetic, not a bug.
- LLM features require `OPENAI_API_KEY`; otherwise the deterministic rule-based planner is used.
- Datasets are user-uploaded (CSV/XLSX/XLS); there is no bundled demo dataset.

## 4. Commands
```bash
# backend
cd backend && python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
pytest -q

# frontend
cd frontend && npm install && npm run dev

# full stack (Docker)
docker compose up --build
```

## 5. Next task
All specified modules and deliverables are implemented and verified. Optional
follow-ups: a CI workflow (pytest + `npm run build`), PostgreSQL deployment notes,
and code-splitting the frontend bundle to remove the >500 kB chunk warning.
