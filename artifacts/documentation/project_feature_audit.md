# CivicAI — Project Feature Audit

**Audit Date:** 2026-12-06  
**Audited Codebase:** `c:\Users\soora\Desktop\PRANAV CIVIC\rahath-mast front end\rahath-master`  
**Audit Basis:** Direct inspection of `backend/app/`, `frontend/src/`, `schema.sql`, `seed.sql`, and live verification against the restored local backend (`http://127.0.0.1:8000`), frontend (`http://localhost:3000`), and Supabase project.

---

## 1. Project Folder Structure Summary

```text
rahath-master/
├── schema.sql                       # PostgreSQL + pgvector schema (5 tables, HNSW index, match_complaints RPC)
├── seed.sql                         # 8 departments & 6 demo officers
├── PROJECT.md / PROGRESS.md         # Build specification & phase log (Phases 0–8 complete)
├── backend/
│   ├── requirements.txt             # FastAPI, Pydantic v2, Uvicorn, google-genai, supabase, httpx
│   ├── .env / .env.example          # Environment configuration
│   ├── app/
│   │   ├── main.py                  # FastAPI entry point + CORS + / + /api/health
│   │   ├── core/                    # config.py, supabase.py
│   │   ├── api/                     # complaints.py, incidents.py, dashboard.py
│   │   ├── schemas/                 # complaint.py, incident.py, dashboard.py
│   │   └── services/                # gemini_service, embedding_service, similarity_service,
│   │                                # clustering_service, incident_intelligence_service, sla_service
│   └── scripts/                     # 17 test, seed, audit, and cleanup scripts
└── frontend/
    ├── package.json                 # Next.js 16.3.1, React 19.2.8, TypeScript 5, Tailwind CSS 4, lucide-react
    └── src/
        ├── app/                     # layout.tsx, page.tsx, globals.css
        └── components/              # CitizenComplaintForm, CitizenTrackingView, AIAnalysisCard,
                                     # OfficerDashboard, IncidentDetailView, ComplaintDetailModal
```

---

## 2. Feature Inventory (Implemented vs. Verified vs. Partial vs. Unverified)

### A. Verified Working Features (Confirmed in Live Restored Environment)
| Feature | Source Files | Verification Evidence |
| :--- | :--- | :--- |
| **Backend Health & OpenAPI** | `backend/app/main.py` | `GET /` and `GET /api/health` return `200 OK` (`gemini_configured: true`, `supabase_configured: true`); 16 OpenAPI paths registered. |
| **Database Schema & Seed Data** | `schema.sql`, `seed.sql` | Verified in restored Supabase: 8 `departments`, 6 `officers`, `incidents`, `complaints`, `complaint_timeline` active. |
| **Citizen Grievance Submission & Auto-Triage** | `CitizenComplaintForm.tsx`, `POST /api/complaints`, `gemini_service.py` | Verified with live complaint `7dac3e3f-bebc-499a-b1fa-1b24521f3dce` (`Street Lighting`, `HIGH`, severity `6/10`, `48h` SLA, `ANALYZED`). |
| **Gemini Structured Analysis** | `backend/app/services/gemini_service.py` | Verified live with `gemini-3.6-flash` and Pydantic `AIAnalysisResult` validation (`category`, `department`, `priority`, `severity`, `sentiment`, `summary`, `recommended_action`, `sla_hours`, `reasoning`). |
| **768-dim Embedding Generation** | `backend/app/services/embedding_service.py` | Verified live `gemini-embedding-001` with Matryoshka truncation (`768` floats) stored in `complaints.embedding`. |
| **Incident Creation & Association** | `clustering_service.py`, `incidents.py` | Verified complaint linked to `incident_id` `f5f6afc3-7122-4a34-b35f-2b10510bc49e` (`Street Lighting Issue — Central Bus Stand`). |
| **Complaint Timeline Tracking** | `CitizenTrackingView.tsx`, `GET /api/complaints/{id}` | Verified 3 chronological events (`COMPLAINT_CREATED`, `INCIDENT_SPAWNED`, `AI_ANALYSIS_COMPLETED`) persisted and displayed. |
| **Officer Command Center & Stats** | `OfficerDashboard.tsx`, `GET /api/dashboard/stats`, `GET /api/incidents`, `GET /api/complaints` | Verified live counts (`total_complaints`, `pending`, `high_priority`, `active_incidents`, `departments_count=8`, `officers_count=6`) and UI rendering. |
| **Incident Detail & AI Brief View** | `IncidentDetailView.tsx`, `GET /api/incidents/{id}` | Verified Incident Detail view, 4-pillar `ai_brief`, and urgency score computation. |
| **Department & Officer Listing** | `dashboard.py` (`/api/departments`, `/api/officers`) | Verified returning all 8 departments and 6 officers from Supabase. |

### B. Implemented in Code (Pure Logic Verified / Live DB Write Lifecycle Not Exercised in Current Session)
| Feature | Source Files | Status Note |
| :--- | :--- | :--- |
| **Duplicate Auto-Merge (`>= 0.85`) & Related Flag (`0.70–0.85`)** | `similarity_service.py`, `clustering_service.py` | Cosine math verified (`0.9541` duplicate vs `0.6136` unrelated); `match_complaints` pgvector RPC & TF-IDF fallback implemented in code; multi-complaint cluster merge not yet triggered on the restored DB (currently 1 complaint/incident). |
| **Officer Assignment, Status Transition & Resolution** | `ComplaintDetailModal.tsx`, `PATCH /assign`, `PATCH /status`, `POST /resolve` | Endpoints and UI controls fully implemented; mutation lifecycle not executed on the restored DB during this audit to avoid altering existing user state prematurely. |
| **SLA Countdown, Breach & Auto-Escalation** | `sla_service.py`, `POST /escalate` | `compute_sla_state` pure logic verified across all 5 states (`WITHIN_SLA`, `APPROACHING_SLA`, `SLA_BREACHED`, `RESOLVED_WITHIN_SLA`, `RESOLVED_OVERDUE`); live DB breach/escalation persistence not triggered because current complaints are within SLA. |
| **Emerging Incident Burst Detection** | `incident_intelligence_service.py` | Pure urgency scoring (`0–100`) and burst detection (`>=3` in 4h, `>=5` in 12h, or `<48h` & `>=50%` trend) verified in-memory; requires >=3 clustered complaints in DB to trigger `emerging = True` live. |
| **Cached Demo Fallback** | `gemini_service.py` (`DEMO_FALLBACK_RESPONSE`) | Implemented for the Central Bus Stand street-lights prompt when `GEMINI_API_KEY` is missing or fails; live Gemini succeeded (`is_fallback=False`). |

### C. Partially Implemented Features (Gaps Found in Source Code)
1. **AI Resolution Brief (`clustering_service.py`):** `generate_ai_resolution_brief` uses deterministic department templates populated with top extracted keywords and sample quotes, rather than an LLM synthesis call.
2. **Officer Assignment Validation & Filtering (`complaints.py`, `ComplaintDetailModal.tsx`, `seed.sql`):**
   - `assign_complaint` queries the `officers` table (`officer_res`) but does not enforce validation on the result.
   - `ComplaintDetailModal.tsx` does not filter the officer dropdown by the selected department.
   - `seed.sql` seeds 8 departments but only 6 officers (`Street Lighting` and `Parks & Environment` have no seeded officers).
3. **`REOPENED` Lifecycle (`complaints.py`, UI selects):** Backend allows `REOPENED` status, but transitioning from `RESOLVED` to `REOPENED` does not clear `resolved_at`, and frontend `<select>` elements omit `REOPENED`.
4. **API Base URL Consistency:** Citizen components (`CitizenComplaintForm.tsx`, `CitizenTrackingView.tsx`) read `NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000"`, while Officer components (`OfficerDashboard.tsx`, `IncidentDetailView.tsx`, `ComplaintDetailModal.tsx`) hardcode `"http://127.0.0.1:8000"`.
5. **Write-on-Read SLA Sync (`complaints.py`, `sla_service.py`):** `GET /api/complaints` evaluates and writes DB escalation updates synchronously per overdue item inside a `GET` request.
6. **Frontend Error Handling & Lint Hygiene:** `OfficerDashboard.tsx` does not show an error banner on failed fetches; `npm run lint` reports 14 ESLint errors and 22 warnings; `layout.tsx` still uses `"Create Next App"` `<title>`; mobile `390px` layout clips wide `OfficerDashboard` tables.

### D. Planned / Not Implemented Features (Out of Scope / `PROJECT.md` P2–P3)
- **Analytics Charts (`Recharts`):** Mentioned in `PROJECT.md` stack, but `recharts` is not installed in `frontend/package.json` and no chart components exist.
- **Authentication & Role-Based Access Control:** Portal switcher in `page.tsx` is a client-side toggle with hardcoded `"Rajesh Kumar"` officer context.
- **P3 Future Scope (Explicitly Excluded in `PROJECT.md`):** Fraud/message verification, voice input, multilingual translation, GIS map view, image upload/vision AI, and external government/Aadhaar API integration.
