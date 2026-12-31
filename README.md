# InsightOS — AI-Powered Business Intelligence Copilot

InsightOS turns raw business data into a governed analytics workspace: **upload any
CSV/Excel file**, get automatic profiling, cleaning, KPIs, visualisations, an AI
copilot, ML insights and exportable reports — all computed **deterministically**,
with the LLM only *planning and narrating* (never executing arbitrary code).

Upload your own CSV or Excel file to get started — the platform is fully generic and
works with arbitrary tabular data from any domain.

---

## Feature overview

| # | Module | What it does |
|---|--------|--------------|
| 1 | **User auth** | Register / login (JWT), PBKDF2-HMAC-SHA256 password hashing (stdlib). |
| 2 | **Datasets** | Upload CSV/XLSX/XLS, list, rename, delete, preview. |
| 3 | **Profiling** | Shape, dtypes, missing values, unique counts, stats, outliers, identifier & date detection, correlation matrix, quality score + issues. |
| 4 | **Cleaning engine** | Whitelisted operations (drop duplicates/missing/columns, fill, rename, type cast, trim, clip outliers) with preview & history. |
| 5 | **Analytics engine** | Automatic KPIs, insights, numeric/categorical summaries, time series, correlation, anomalies, segments, trends. |
| 6 | **Visualisation engine** | Chart recommendations + builders (bar, hbar, line, area, pie, donut, scatter, histogram, box, heatmap). |
| 7 | **BI dashboard** | Interactive dataset workspace: KPIs, charts, cleaning, copilot and reports in one place. |
| 8 | **AI copilot** | Natural-language Q&A over the dataset via a **controlled query layer** (whitelisted ops + column validation). Rule-based fallback when no LLM key. |
| 9 | **ML & insights** | IsolationForest anomalies, KMeans segmentation, trend analysis. |
| 10 | **Reports** | PDF (reportlab), Excel (openpyxl) and CSV export. |
| 11 | **History** | Per-dataset activity log and analysis history. |

---

## Architecture

```
┌──────────────────────────┐        ┌──────────────────────────────────────┐
│  React + TS + Vite + TW  │  /api  │  FastAPI (Pydantic v2, SQLAlchemy 2) │
│  Recharts · Router · Axios│ ─────▶ │  services: profiling · cleaning ·    │
└──────────────────────────┘  proxy │  analytics · visualisation ·         │
                                    │  ai/copilot · reports · ml           │
                                    └───────────────┬──────────────────────┘
                                                    │
                                     RAW file ─▶ CLEANED parquet
                                  (storage/uploads) (storage/datasets)
```

- **Deterministic by design** — every number comes from Pandas/NumPy/SQL, not the LLM.
- **Controlled query layer** — the copilot maps questions to a whitelist of validated
  operations; **no AI-generated Python/SQL is ever executed**.
- **Data lineage** — RAW is never overwritten; cleaning produces a separate `current`
  artefact per dataset (parquet).

See [docs/architecture.md](docs/architecture.md) for details.

---

## Tech stack

- **Backend:** Python 3.11+, FastAPI, Pydantic v2, Pandas, NumPy, PyArrow,
  scikit-learn, SQLAlchemy 2, SQLite (local) / PostgreSQL-compatible, reportlab, openpyxl.
- **Frontend:** React 18, TypeScript, Vite 5, Tailwind CSS, Recharts, Lucide, React Router v6, Axios.
- **AI:** any OpenAI-compatible endpoint (configurable base URL/model); optional.

---

## Repository layout

```
backend/            FastAPI app (app/{api,core,models,schemas,services,utils}), tests
frontend/           React + Vite app (src/{components,pages,lib,store})
docs/               Architecture documentation
docker-compose.yml  Full local stack (frontend + backend)
```

---

## Quick start (local, no Docker)

### 1. Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # optional: add OPENAI_API_KEY to enable the LLM
uvicorn app.main:app --reload --port 8000
```

API docs: <http://localhost:8000/docs> · health: <http://localhost:8000/api/health>

### 2. Frontend

```bash
cd frontend
npm install
cp .env.example .env          # defaults are fine for local dev
npm run dev
```

Open <http://localhost:5173>, register an account, then **upload a CSV/Excel file** to
create your first dataset.

> The Vite dev server proxies `/api` to `http://localhost:8000` (see `frontend/vite.config.ts`).

---

## Run with Docker

```bash
docker compose up --build
# frontend: http://localhost:8080
# API docs: http://localhost:8000/docs
```

- Uploads, generated reports and the SQLite DB are persisted in the `insightos_storage`
  volume.
- Override secrets/config via environment or a `.env` file next to `docker-compose.yml`:

```bash
INSIGHTOS_SECRET_KEY=$(python -c "import secrets;print(secrets.token_urlsafe(48))")
OPENAI_API_KEY=sk-...        # optional
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o-mini
```

---

## The AI copilot (and why it is safe)

- With an LLM configured, the model receives **schema metadata + the user question**
  and returns a **structured plan** (operation, columns, filters) — not code.
- Without an LLM, a deterministic **rule-based planner** handles the common question
  types (KPI questions, top-N, distributions, correlations, data quality, findings).
- Every plan is validated against the dataset’s real columns and a fixed operation
  whitelist before execution. The narrative answer is generated from the computed
  result. **No AI output is ever executed as code or SQL.**

---

## Testing

```bash
cd backend
pytest -q         # 30 tests: auth, datasets, cleaning, analytics KPI math, AI, reports
```

Frontend type-check / production build:

```bash
cd frontend
npm run lint      # tsc --noEmit
npm run build     # tsc -b && vite build
```

---

## Security & configuration

- **No hardcoded secrets** — all config is environment-driven (`INSIGHTOS_*`, `OPENAI_*`).
  See `backend/.env.example` and `frontend/.env.example`.
- Passwords are hashed (PBKDF2-HMAC-SHA256, per-user salt); JWT (HS256) protects the API.
- Uploaded files are stored on disk; use the governed cleaning engine to transform them.
- CORS origins are configurable via `INSIGHTOS_CORS_ORIGINS`.

---

## License

Provided as a demonstration/reference implementation.
