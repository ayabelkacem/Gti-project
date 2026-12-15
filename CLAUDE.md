# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project overview

**AI Performance portal (GTI Financial Software)** — a manager-facing dashboard and ML analytics project for predicting and acting on employee risk. Two main surfaces:

- **`backend/`** — FastAPI server that serves a React SPA and talks to an Oracle DB.
- **`frontend/`** — React + Vite SPA for managers (login, dashboard, risk analysis, anomaly review, employee directory, profile).
- **`dashboard.py`** — Stand-alone Streamlit prototype of the same data (Vue d'ensemble, Fiche collaborateur, Clusters, Anomalies). Useful as a quick-look UI without running FastAPI.
- **Root-level `axe1_*.py`, `axe2_*.py`, `axe3_*.py`, `axe4_*.py`** — A four-stage ML pipeline run as flat scripts (no orchestrator). Each axis writes its own CSVs/JSONs that the next stage consumes.

## Four-axis ML pipeline

Run sequentially — each axis depends on the CSVs produced by the previous one.

1. **Axe 1 — GPI regression** (current GPI prediction): `gti_clean.py` → `gti_recalc_gpi.py` → `build_axe1_features.py` → `axe1_augment.py` / `axe1_bootstrap.py` / `axe1_ridge.py` → `axe1_finalize.py`. Output: `axe1_final_predictions.csv`, `axe1_metrics.json`.
2. **Axe 2 — Risk classifier** (will-collaborator-be-at-risk): `axe2_split_and_augment.py` → `axe2_trend.py` / `axe2_risk_label.py` → `axe2_smote_evaluation.py` / `axe2_rf_comparison.py` / `axe2_cv_evaluation.py` → `axe2_final_model.py` → `axe2_finalize.py`. Output: `axe2_final_predictions.csv`, `axe2_trend_table.csv`.
3. **Axe 3 — Anomalies & clustering**: `axe3_isolation_forest.py`, `axe3_anomaly.py`, `axe3_clustering.py`, `axe3_crosscheck.py`. Output: `axe3_anomalies.csv`, `axe3_anomalies_isolation_forest.csv`, `axe3_clusters.csv`.
4. **Axe 4 — Recommendations & explainability**: `axe4_recommendation_engine.py`, `axe4_shap_axe1.py`, `axe4_shap_axe2.py`. Output: `axe4_recommendations.json`, `axe4_shap_axe*_explanations.csv`.

Supporting: `build_full_history.py`, `build_charge.py` (computes `charge_6m_par_collaborateur.csv` from `INTRANET_GTI_TEST_ALLOCATION_RESSOURCE.csv` — used by Axe 4).

## Data flow

```
results.xlsx (HR source)
  └─ gti_clean.py            → results_cleaned.xlsx
  └─ gti_recalc_gpi.py       → results_cleaned_with_gpi.xlsx
  └─ build_axe1_features.py  → axe1_feature_table.csv
  └─ ... (Axe 1 ML)          → axe1_final_predictions.csv
INTRANET_GTI_TEST_ALLOCATION_RESSOURCE.csv
  └─ build_charge.py         → charge_6m_par_collaborateur.csv
  └─ ... (Axe 2/3/4)         → final CSVs/JSONs
backend/main.py              → serves all CSVs/JSONs over HTTP
frontend/src/pages/*.jsx     → consumes backend, renders dashboard
```

The backend (`main.py`) reads the final CSV/JSON outputs of Axes 1–4 directly from disk (`DATA_DIR` resolved to the repo root). It does **not** import or re-run the ML pipeline. To refresh the dashboard after re-running axes, just restart the FastAPI process.

## Common commands

### Backend (FastAPI)

```bash
# from repo root, with .venv activated
.venv/Scripts/python.exe -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

Oracle thick-mode is initialized in `get_db_connection()` (`backend/main.py:83` and `backend/live_db.py:28`) — it requires Oracle Instant Client at `C:\oracle\instantclient_21_x\instantclient_23_26`. Configure `DB_HOST`, `DB_PORT`, `DB_SERVICE`, `DB_USER`, and `DB_PASSWORD` as environment variables for live DB access. Routes under `/api/live/*` (in `live_db.py`) are the only ones that hit the real DB; everything else reads the static CSVs.

### Frontend (React + Vite)

```bash
cd frontend
npm install
npm run dev        # dev server with HMR (default: http://localhost:5173)
npm run build      # production build → dist/
npm run lint       # eslint .
npm run preview    # serve built bundle
```

Frontend hits the backend at `http://localhost:8000` (hardcoded in `App.jsx`).

### Streamlit prototype

```bash
streamlit run dashboard.py
```

### Running the ML pipeline end-to-end

There is no Makefile or orchestrator — run the axis scripts in order from the repo root. Each script is standalone and writes its outputs next to itself.

## Architecture notes

### Backend (`backend/main.py`)

- Single FastAPI app; routers registered at module load (`app.include_router(live_router)`).
- All "data" endpoints (`/api/collaborateurs`, `/api/anomalies`, `/api/recommendations`, etc.) load CSVs from disk via `load_*` helpers at request time — no caching layer beyond FastAPI's defaults.
- `/api/live/*` router in `live_db.py` is the **only** code path that mutates the Oracle DB (read `UTILISATEUR` + `HIERARCHIE`, write whitelisted contact fields, reversible `FLG_SUSPENDU` deactivate/reactivate).
- Auth: in-memory `_current_manager` global (see `main.py:62`). Demo credentials: `manager` / `password` at `/api/auth/login`.
- Editable employee fields are explicitly whitelisted in `EDITABLE_FIELDS` (`live_db.py:38`) — `USR_MOTDEPASSE`, `RIB`, `SAL_REGIE`, `GRADE`, `CONTRAT` etc. are deliberately excluded.

### Frontend (`frontend/src/`)

- `App.jsx` is the only router. It gates everything except `/login` and `/` on `loggedIn` state. Each protected route repeats the same `<Sidebar />` + `<TopBar />` + `<main>` shell — there is no layout component to extract that yet.
- Pages: `Overview`, `CollaboratorDetail`, `ClientIdsPage` (employee directory), `Clusters`, `Anomalies`, `RiskAnalysis`, `Profile`, `Notifications`, plus a public `Landing` and `Login`.
- `CollaboratorDetail` (the employee card) is intentionally minimal: a summary header with the profile status (stable / en déclin / à risque) + the Responsable (manager), plus forecast / SHAP factors / recommendations. Edit + activate/deactivate are NOT here — they live in `ClientIdsPage` (@live edit modal / deactivate action). The live card shows Responsable, status, and read-only email/phones.
- Styling is a single monolithic `App.css` (86 KB). Page-specific CSS lives next to pages (e.g. `Landing.css`).
- Data fetching is via plain `axios.get(...)` inside `useEffect` — there is no React Query / SWR.

### Employee ID convention

Matricules are returned as plain integer strings in API responses (`format_employee_id` in `main.py` and `live_db.py`); the frontends don't re-format.

Names are **not** embedded in the ID. Instead they are supplied in a separate `full_name` field, sourced from `employee_names.csv` (`employee_name_map()` / `employee_display()` in `main.py`). The display rule:

- **ClientIdsPage (directory table)** shows a dedicated **ID column** (bare numeric, e.g. `4302`) and a separate **Name column** — no name-in-ID.
- **Everywhere else** an employee is referenced (Overview attention cards + top/bottom tables, RiskAnalysis escalation queue / interventions / matrix tooltips, Notifications titles) renders **`id - name`** (e.g. `4302 - Camille Durand`), via `employee_display()` on the backend and inline `${id} - ${full_name}` on the frontend.

Note: `employee_display()` falls back to the bare id when a matricule has no matching name.

### Risk buckets

`RISK_BUCKET_MAP` (`main.py:179`) maps Axe 2's `action_recommandee` text labels → `high` / `medium` / `low`. Update it if Axe 2's label vocabulary changes.

## Data cleaning rules (from `cleaning_decisions_report.md`)

Conservative cleaning: no rows dropped. Out-of-range metric values are nulled (set to `NA`), preserving the rest of the row.

- `ASSIDUITE`: `0 < x < 120`
- `PROD`: `0 < x < 120`
- `QUAL`: `-300 < x < 100`
- `DEPASS`: `-100 < x < 100`

GPI is recalculated after cleaning (`gti_recalc_gpi.py`).
