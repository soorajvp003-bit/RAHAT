# PROJECT RECOVERY REPORT — CivicAI (`rahath-master/`)

**Inspection Date:** 2026-12-05  
**Investigated Path:** `c:\Users\soora\Desktop\PRANAV CIVIC\rahath-mast front end\rahath-master`  
**Source Archive:** `c:\Users\soora\Desktop\PRANAV CIVIC\rahath-mast front end.zip`  
**Mode:** Read-only code inspection and environment verification (no source code or database modifications performed)

---

## 1. Project Identity & Version Comparison

- **Project Name:** CivicAI — AI-Powered Grievance Intelligence & Resolution System (Smart India Hackathon / Hackathon Build).
- **Documented Completion State (`PROGRESS.md`):**
  - **Phases 0–8:** Marked `completed` (Setup, Database, Core Complaint Flow, AI Analysis, Embeddings + Clustering, Seed Demo Data, Officer Dashboard, SLA + Escalation, Stabilize + Sleep Buffer).
  - **Phases 9–10:** Marked `not started` (Morning Polish, Rehearsal + Freeze).
- **Comparison with Other Local Copy (`c:\Users\soora\Desktop\civic ai\rahath-master\rahath-master`):**
  - Every application source file in `backend/app/`, `frontend/src/`, `schema.sql`, `seed.sql`, `PROJECT.md`, and `PROGRESS.md` has the **exact same SHA-256 hash** across both directories.
  - Only two non-core differences exist in the `PRANAV CIVIC` copy:
    1. Presence of a root `.env` file (matching `backend/.env`).
    2. `backend/scripts/test_gemini.py` was modified at `2026-08-19 06:48:36` (newer than the `06:02:06` timestamps in `c:\Users\soora\Desktop\civic ai`).
  - **Conclusion:** This directory contains the latest observed application codebase for CivicAI (through Phase 8 plus an undocumented Incident Intelligence module).

---

## 2. Complete Project Inventory

### Root Directory (`rahath-master/`)
| File | Purpose |
| :--- | :--- |
| `PROJECT.md` | Authoritative architecture, scope, priority hierarchy (P0–P3), API contract, AI JSON contract, and clustering rules. |
| `PROGRESS.md` | Phase-by-phase build log (Phases 0–8 completed; Phases 9–10 not started). |
| `schema.sql` | PostgreSQL + `pgvector` schema (5 tables, HNSW vector index, `match_complaints` cosine similarity RPC). |
| `seed.sql` | Idempotent SQL seed for 8 municipal departments and 6 demo officers. |
| `.env` | Local environment variables (present; values redacted). |
| `.gitignore` | Ignores `.env`, `.env.local`, `node_modules/`, `.next/`, `.venv/`, `__pycache__/`, etc. |

### Backend (`rahath-master/backend/`)
- **Entry Point:** `app/main.py` (`app = FastAPI(...)`, runnable via `uvicorn app.main:app --host 127.0.0.1 --port 8000` from `backend/`). Note: there is no `backend/main.py`; the package entry point is `app.main:app`.
- **Virtual Environment:** `backend/.venv` (Python 3.11.9, all declared packages installed).
- **Environment Files:** `backend/.env` (configured) and `backend/.env.example` (template).
- **Dependencies (`backend/requirements.txt`):**
  - `fastapi>=0.110.0` (installed: `0.141.1`)
  - `uvicorn[standard]>=0.28.0` (installed: `0.52.3`)
  - `pydantic>=2.6.0` (installed: `2.13.4`)
  - `pydantic-settings>=2.2.0` (installed: `2.15.0`)
  - `python-dotenv>=1.0.1` (installed: `1.2.3`)
  - `google-genai>=1.0.0` (installed: `2.18.1`)
  - `google-generativeai>=0.8.0` (installed: `0.8.6`)
  - `httpx>=0.27.0` (installed: `0.28.1`)
  - `supabase>=2.4.0` (installed: `2.31.0`)

#### Backend Source Modules (`backend/app/`)
| Module | Responsibility |
| :--- | :--- |
| `app/main.py` | FastAPI app initialization, CORS middleware, router registration, `/` and `/api/health`. |
| `app/core/config.py` | `Settings` via `pydantic_settings` reading `.env` (`SUPABASE_URL`, `SUPABASE_KEY`, `GEMINI_API_KEY`, `PORT`, `ENVIRONMENT`, `CORS_ORIGINS`). |
| `app/core/supabase.py` | Lazy singleton `get_supabase_client()` returning `None` if URL/key are missing or placeholder. |
| `app/api/complaints.py` | Complaint CRUD, AI triage trigger, similarity search, officer assign/status/resolve/escalate endpoints. |
| `app/api/incidents.py` | Incident cluster listing (with `sort_by=urgency`) and detail retrieval enriched with dynamic Incident Intelligence. |
| `app/api/dashboard.py` | Dashboard KPI aggregation (`/api/dashboard/stats`), `/api/departments`, `/api/officers`. |
| `app/schemas/complaint.py` | Request/response Pydantic models (`ComplaintCreateRequest`, `ComplaintDetailResponse`, `SLAMetrics`, `TimelineEvent`, etc.). |
| `app/schemas/incident.py` | Incident cluster models (`IncidentResponse`, `IncidentDetailResponse`, `AIResolutionBrief`, `IncidentIntelligence`, `SimilarComplaintsResponse`). |
| `app/schemas/dashboard.py` | `DashboardStatsResponse`, `DepartmentResponse`, `OfficerResponse`. |
| `app/services/gemini_service.py` | Structured complaint classification with `gemini-3.6-flash`, Pydantic `AIAnalysisResult` validation, and cached demo fallback. |
| `app/services/embedding_service.py` | 768-dim Matryoshka embeddings via `gemini-embedding-001` (with `google-genai` and legacy `google-generativeai` fallback). |
| `app/services/similarity_service.py` | `MERGE_THRESHOLD = 0.85`, `RELATED_THRESHOLD = 0.70`; pgvector RPC -> Python vector cosine -> TF-IDF + bigram cosine fallback. |
| `app/services/clustering_service.py` | Incident merge/spawn logic, timestamp-based `trend_pct` velocity, keyword/quote extraction, and `generate_ai_resolution_brief`. |
| `app/services/sla_service.py` | Dynamic SLA state (`WITHIN_SLA`, `APPROACHING_SLA` ≤25%, `SLA_BREACHED`, `RESOLVED_*`), auto-escalation sync, manual escalation. |
| `app/services/incident_intelligence_service.py` | Deterministic 0–100 urgency scoring (severity 40, impact 25, trend 15, SLA 20), `detect_emerging_incident`, and `why_urgent` explanations. |

#### Backend Scripts (`backend/scripts/` — 17 scripts)
- **Verification / Test Scripts:** `test_gemini.py`, `test_db.py`, `test_phase3.py`, `test_phase4.py`, `test_phase6_backend.py`, `test_phase7_sla.py`, `test_incident_intelligence.py`, `audit_incident_intelligence.py`, `stress_intelligence_test.py`, `demo_live_complaints_test.py`.
- **Database / Utility Scripts (mutating or read-only helpers):** `seed_demo.py`, `reset_clean_baseline.py`, `cleanup_test_artifacts.py`, `clean_db.py`, `migrate_embedding_dim.py`, `list_all_complaints.py`, `scratch_check.py`.

### Frontend (`rahath-master/frontend/`)
- **Entry Point:** `src/app/page.tsx` (rendered inside `src/app/layout.tsx`, served via `npm run dev` / `npm run start`).
- **Config Files:** `package.json`, `next.config.ts` (empty default `NextConfig`), `tsconfig.json`, `eslint.config.mjs`, `postcss.config.mjs`.
- **Environment Files:** `frontend/.env.local` and `frontend/.env.example` are **not present**.
- **Dependencies (`frontend/package.json`):** `next@16.3.1`, `react@19.2.8`, `react-dom@19.2.8`, `lucide-react@^1.32.0`, `clsx@^2.1.1`, `tailwind-merge@^3.6.0`; Dev: `typescript@^5`, `tailwindcss@^4`, `@tailwindcss/postcss@^4`, `eslint@^9`, `eslint-config-next@16.3.1`.
- **Components (`frontend/src/components/`):**
  - `OfficerDashboard.tsx` (KPI bar, Ward 14 centerpiece card, incident grid with urgency/emerging filters & sort, searchable/filterable grievance table)
  - `IncidentDetailView.tsx` (incident hero, emerging alert banner, 4-factor urgency breakdown, 4-pillar AI Resolution Brief, underlying complaints table)
  - `ComplaintDetailModal.tsx` (grievance detail, SLA card, officer assign/status/resolve/escalate actions, AI analysis tab, similar matches tab, timeline tab)
  - `CitizenComplaintForm.tsx` (citizen grievance form, rehearsed demo auto-fill button, tracking ID receipt, embedded `AIAnalysisCard`)
  - `CitizenTrackingView.tsx` (UUID search, status & SLA badges, re-analyze trigger, `AIAnalysisCard`, chronological timeline)
  - `AIAnalysisCard.tsx` (priority/sentiment pills, severity meter, department/SLA summary, executive summary, recommended action, reasoning bullets, fallback badge)

---

## 3. Registered API Endpoints (15 Routes Verified from `/openapi.json`)

| Method | Path | Purpose |
| :--- | :--- | :--- |
| `GET` | `/` | Service banner & status |
| `GET` | `/api/health` | Health + `gemini_configured` / `supabase_configured` flags |
| `POST` | `/api/complaints` | Submit complaint + automatic Gemini triage + embedding + clustering |
| `GET` | `/api/complaints` | List complaints (paginated, optional `status` filter) + SLA sync |
| `GET` | `/api/complaints/{complaint_id}` | Complaint details + timeline + SLA sync |
| `POST` | `/api/complaints/{complaint_id}/analyze` | Re-run Gemini analysis + clustering |
| `GET` | `/api/complaints/{complaint_id}/similar` | Cosine similarity search (`pgvector` / Python / TF-IDF) |
| `PATCH` | `/api/complaints/{complaint_id}/assign` | Assign department & officer + log timeline |
| `PATCH` | `/api/complaints/{complaint_id}/status` | Transition status + log timeline |
| `POST` | `/api/complaints/{complaint_id}/resolve` | Resolve with mandatory notes + log timeline |
| `POST` | `/api/complaints/{complaint_id}/escalate` | Manual officer escalation + log timeline |
| `GET` | `/api/incidents` | List incidents with urgency intelligence (supports `sort_by=urgency`) |
| `GET` | `/api/incidents/{incident_id}` | Incident detail + AI brief + intelligence + complaints |
| `GET` | `/api/dashboard/stats` | Aggregated KPI counts |
| `GET` | `/api/departments` | List seeded departments |
| `GET` | `/api/officers` | List seeded officers |

*(Note: `/` + 15 `/api/*` routes = 16 paths total in OpenAPI.)*

---

## 4. Architecture & Documentation Discrepancies Observed in Source

1. **Authentication:** No authentication or RBAC is implemented. `src/app/page.tsx` provides a client-side toggle between `Officer Command Center` and `Citizen Grievance Portal`, and the Officer UI defaults to `"Rajesh Kumar"`.
2. **Charting Library (`recharts`):** `PROJECT.md` lists `Recharts` in the frontend stack, but `recharts` is not in `frontend/package.json` or used in any component.
3. **Undocumented Feature (`incident_intelligence_service.py`):** `PROGRESS.md` stops at Phase 8 without mentioning `incident_intelligence_service.py`, yet full urgency scoring (`0–100`) and emerging-incident burst detection are implemented in the backend and wired into `OfficerDashboard.tsx` and `IncidentDetailView.tsx`.
4. **AI Resolution Brief Implementation:** `clustering_service.py` (`generate_ai_resolution_brief`) synthesizes `explanation` and `recommended_action` using deterministic department-matched templates populated with extracted cluster keywords and sample quotes rather than making a live Gemini LLM call.
5. **Test Coverage Format:** All backend tests are standalone `httpx` / Supabase scripts under `backend/scripts/` (many mutate the configured Supabase database despite having teardown blocks); there is no `pytest` unit suite and no frontend test suite.
