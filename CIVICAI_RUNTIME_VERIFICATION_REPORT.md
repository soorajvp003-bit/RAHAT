# CIVICAI RUNTIME VERIFICATION REPORT

**Verification Date:** 2026-12-05  
**Target Directory:** `c:\Users\soora\Desktop\PRANAV CIVIC\rahath-mast front end\rahath-master`  
**Mode:** Non-destructive inspection, runtime verification, and risk audit (zero source code or database modifications)

---

## 1. Project Identity

- **Project Name:** CivicAI — AI-Powered Grievance Intelligence & Resolution System
- **Version Identification:**
  - `PROGRESS.md` records **Phases 0–8 as `completed`** and **Phases 9–10 as `not started`**.
  - UI header badge displays `v0.6 · Grievance Intelligence`; backend `Settings.VERSION` is `0.1.0`.
  - Source code includes an undocumented post-Phase 8 enhancement: `backend/app/services/incident_intelligence_service.py` (urgency scoring + emerging incident detection), wired into `backend/app/api/incidents.py`, `OfficerDashboard.tsx`, and `IncidentDetailView.tsx`.
- **Folder Path:** `c:\Users\soora\Desktop\PRANAV CIVIC\rahath-mast front end\rahath-master` (extracted from `rahath-mast front end.zip`).
- **Intended SIH Project Assessment:** **Yes.** All schema tables (`schema.sql`), 8 departments & 6 officers (`seed.sql`), Ward 14 cluster demo logic (`seed_demo.py`), Gemini AI pipeline, `pgvector` clustering, SLA engine, and dual-portal Next.js UI match the `PROJECT.md` specification.
- **Comparison with Other Copies on Machine:**
  - Compared file-by-file (SHA-256 hashes, excluding `.venv`, `node_modules`, `.next`, `__pycache__`) against `c:\Users\soora\Desktop\civic ai\rahath-master\rahath-master`.
  - Every application source file in `backend/app/`, `frontend/src/`, `schema.sql`, `seed.sql`, `PROJECT.md`, and `PROGRESS.md` is **byte-for-byte identical**.
  - `PRANAV CIVIC\rahath-mast front end\rahath-master` has newer timestamps (`2026-08-19 06:36–06:49` vs `06:02`), an extra root `.env` file, and an updated `backend/scripts/test_gemini.py`. No newer source version was found on Desktop.

---

## 2. Environment

- **OS:** Windows 11
- **Python:** `3.11.9` (system and `backend/.venv/Scripts/python.exe`)
- **pip:** `24.0`
- **Node.js:** `v24.13.0`
- **npm:** `11.6.2`
- **Dependency Installation Status:**
  - **Backend (`backend/.venv`):** All packages in `backend/requirements.txt` are already installed (`fastapi 0.141.1`, `uvicorn 0.52.3`, `pydantic 2.13.4`, `pydantic-settings 2.15.0`, `python-dotenv 1.2.3`, `google-genai 2.18.1`, `google-generativeai 0.8.6`, `httpx 0.28.1`, `supabase 2.31.0`).
  - **Frontend (`frontend/node_modules`):** All packages in `frontend/package.json` (`next@16.3.1`, `react@19.2.8`, `react-dom@19.2.8`, `lucide-react@1.32.0`, `clsx@2.1.1`, `tailwind-merge@3.6.0`, `tailwindcss@4.3.3`, `typescript@5.9.3`, `eslint@9.39.5`, `eslint-config-next@16.3.1`) are already installed cleanly via `package-lock.json`.
- **Environment Configuration Status (no secret values disclosed):**
  - `rahath-master/.env`: Present (`SUPABASE_URL`, `SUPABASE_KEY`, `GEMINI_API_KEY`, `PORT`, `ENVIRONMENT`, `CORS_ORIGINS` all non-placeholder).
  - `rahath-master/backend/.env`: Present (same 6 keys configured, non-placeholder).
  - `rahath-master/backend/.env.example`: Present (placeholders for Supabase & Gemini).
  - `rahath-master/frontend/.env.local`: **Missing.**
  - `rahath-master/frontend/.env.example`: **Missing.**

---

## 3. Backend

- **Entry Point:** `backend/app/main.py` (`app.main:app`), started from `backend/` via `.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000`.
- **Startup Result:** **PASS** — Uvicorn started cleanly and listened on `http://127.0.0.1:8000`.
- **Health Endpoint Result:** **PASS**
  - `GET /` → `200 OK` (`{"service":"CivicAI Backend","version":"0.1.0","status":"online"}`).
  - `GET /api/health` → `200 OK` (`{"status":"ok","gemini_configured":true,"supabase_configured":true}`).
- **API Documentation Result:** **PASS**
  - `GET /docs` → `200 OK`.
  - `GET /openapi.json` → `200 OK`; all 16 OpenAPI paths registered (`/`, `/api/health`, `/api/complaints`, `/api/complaints/{complaint_id}`, `/api/complaints/{complaint_id}/analyze`, `/api/complaints/{complaint_id}/similar`, `/api/complaints/{complaint_id}/assign`, `/api/complaints/{complaint_id}/status`, `/api/complaints/{complaint_id}/resolve`, `/api/complaints/{complaint_id}/escalate`, `/api/incidents`, `/api/incidents/{incident_id}`, `/api/dashboard/stats`, `/api/departments`, `/api/officers`).
- **Database Connectivity (Supabase):** **FAIL / EXTERNAL SERVICE UNREACHABLE**
  - `get_supabase_client()` initializes (`True`), but any query fails with `ConnectError('[Errno 11001] getaddrinfo failed')`.
  - Direct DNS check confirms `socket.gethostbyname(SUPABASE_URL.hostname)` raises `gaierror(11001, 'getaddrinfo failed')`, while `generativelanguage.googleapis.com` resolves normally. This indicates an external/retired Supabase project URL in `backend/.env` rather than a FastAPI startup bug.
  - Consequently, `GET /api/dashboard/stats`, `GET /api/incidents`, `GET /api/complaints`, `GET /api/departments`, and `GET /api/officers` all return **HTTP 500**.
- **Gemini Connectivity:** **PASS**
  - `backend/scripts/test_gemini.py` succeeded (`CivicAI AI Pipeline Active` using `gemini-3.6-flash` via `google-genai`).
  - In-memory call to `analyze_complaint_with_gemini(...)` succeeded live (`Water Supply`, `HIGH`, severity `7`, SLA `48h`, `is_fallback=False`).
  - In-memory calls to `generate_gemini_embedding(...)` with `gemini-embedding-001` returned `768`-dim vectors; cosine similarity scored `0.9541` for duplicate water complaints (`>= 0.85` merge threshold) and `0.6136` for water vs. garbage (`< 0.70` separate incident).
- **Existing Backend Tests:**
  - `scripts/test_gemini.py`: **PASS** (exit code `0`).
  - `scripts/test_db.py`, `test_phase3.py`, `test_phase4.py`, `test_phase6_backend.py`, `test_phase7_sla.py`, `test_incident_intelligence.py`, `audit_incident_intelligence.py`, `stress_intelligence_test.py`: **NOT EXECUTED** because they execute inserts/deletes against the Supabase instance in `backend/.env`, which is currently unreachable via DNS (and writing to an original SIH database is restricted by audit rules).
  - Pure in-memory service verification of `sla_service.compute_sla_state` and `incident_intelligence_service.compute_incident_intelligence`: **PASS**.

---

## 4. Frontend

- **Startup Result (`npm run dev`):** **PASS** — Next.js `16.3.1` (Turbopack) booted cleanly at `http://localhost:3000` (`Ready in 982ms`).
- **TypeScript (`npx tsc --noEmit`):** **PASS** (0 errors).
- **Production Build (`npm run build`):** **PASS** — Compiled in `17.1s`, static pages generated cleanly (`/` and `/_not-found`).
- **ESLint (`npm run lint`):** **FAIL (Lint Issues Present)** — Exited with code `1`: **36 problems (14 errors, 22 warnings)**, including `react-hooks/set-state-in-effect`, `@typescript-eslint/no-explicit-any`, `react/no-unescaped-entities`, `react-hooks/exhaustive-deps`, and unused `lucide-react` imports.
- **UI Verification (Live Browser at `http://localhost:3000`):**
  - **Officer Command Center:** Renders header, `Municipal Operations Command` banner, 7 KPI cards (`Total Grievances`, `Pending`, `In Progress`, `Resolved`, `Critical Severity`, `Active Clusters`, `SLA Breached`), and all 3 tabs (`Operational Overview`, `Incident Clusters`, `Grievance Reports`). Cards/tables show `0` / empty state because backend DB calls return HTTP 500 (no error banner is surfaced to the officer UI).
  - **Citizen Grievance Portal:** Switching to `#mode-citizen` works; `File Grievance` renders textarea, location, category selector (8 options), `#load-demo-btn` (verified populating `"Central Bus Stand"` + `"Street Lighting"` + rehearsed text without submitting), and submit button. `Track Grievance` renders UUID search input and `Track` button.
  - **Responsive Check:** `1280x800` desktop layout is clean across both portals. At `390x844` mobile, Citizen Portal stacks cleanly, whereas Officer Command Center clips KPI cards, tabs, and the `Grievance Reports` filter bar/table off the right edge due to `overflow-x-hidden` on `<main>` combined with an uncontained table width.
- **Console / Hydration / Module Errors:** **0** React hydration errors, **0** missing module errors, **0** browser console errors from Next.js assets. Network panel logged only the expected **HTTP 500** responses from `/api/dashboard/stats`, `/api/incidents`, and `/api/complaints` caused by Supabase DNS failure.

---

## 5. Integration

- **Frontend / Backend Connectivity:**
  - Browser requests from `http://localhost:3000` successfully reach FastAPI at `http://127.0.0.1:8000` (verified HTTP 500 JSON responses returned by FastAPI, not network timeouts or connection refusals).
- **CORS Configuration:** **PASS**
  - `backend/.env` configures `CORS_ORIGINS=["http://localhost:3000","http://127.0.0.1:3000"]`.
  - Verified `OPTIONS /api/health` and `GET /api/health` return `200 OK` with `access-control-allow-origin` for both `http://localhost:3000` and `http://127.0.0.1:3000`, and live browser requests had **0 CORS errors**.
- **API Base URL Consistency (All 14 `fetch` Calls Audited):**
  - **Uses `NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000"` (5 calls):**
    - `frontend/src/components/CitizenComplaintForm.tsx` (lines 36, 68)
    - `frontend/src/components/CitizenTrackingView.tsx` (lines 54, 66, 89)
  - **Hardcoded `"http://127.0.0.1:8000"` (12 calls across 3 files):**
    - `frontend/src/components/OfficerDashboard.tsx` (lines 120, 126, 133)
    - `frontend/src/components/IncidentDetailView.tsx` (line 104)
    - `frontend/src/components/ComplaintDetailModal.tsx` (lines 141, 150, 157, 162, 183, 210, 239, 264)

---

## 6. Functional Verification

| Workflow | Scope & Verification Evidence | Result |
| :--- | :--- | :--- |
| **Workflow 1: Citizen Complaint Submission** | UI form & demo fill verified (`CitizenComplaintForm.tsx`); Gemini live structured analysis verified (`analyze_complaint_with_gemini` → `Water Supply`, `HIGH`, `7/10`, `48h`). End-to-end `POST /api/complaints` persistence & citizen tracking blocked by Supabase DNS failure (`[Errno 11001]`). | **BLOCKED** *(DB persistence)* / **PASS** *(AI analysis & UI form)* |
| **Workflow 2: Incident Clustering** | Live 768-dim `gemini-embedding-001` generation and cosine threshold math verified (`0.9541 >= 0.85` duplicate, `0.6136 < 0.70` distinct). Live `match_complaints` pgvector RPC & DB `incidents` merge/spawn blocked by unreachable Supabase host. | **BLOCKED** *(pgvector DB)* / **PASS** *(Embeddings & similarity math)* |
| **Workflow 3: Officer Workflow** | Officer Dashboard, Incident Clusters tab, and Grievance Reports tab UI verified; FastAPI endpoints registered. Inspecting/assigning/updating/resolving real records blocked by unreachable Supabase DB. | **BLOCKED** *(DB read/write)* |
| **Workflow 4: SLA & Escalation** | Pure `compute_sla_state` verified across `WITHIN_SLA`, `APPROACHING_SLA`, `SLA_BREACHED`/`ESCALATED`, and `RESOLVED_WITHIN_SLA`. DB auto-escalation persistence (`evaluate_and_sync_complaint_sla`) and `complaint_timeline` writes blocked by unreachable Supabase DB. | **BLOCKED** *(DB persistence)* / **PASS** *(SLA state engine)* |
| **Workflow 5: Incident Intelligence** | Pure `compute_incident_intelligence` verified (`urgency_score=95`, `CRITICAL`, factors `{severity:36, impact:24, trend:15, sla:20}`, `emerging=True`, `why_urgent` populated). Live DB-backed `/api/incidents` enrichment blocked by unreachable Supabase DB. | **BLOCKED** *(DB read)* / **PASS** *(Intelligence engine)* |

---

## 7. Technical Risks (Prioritized)

### Critical
1. **Unreachable Supabase Host in `.env` (`[Errno 11001] getaddrinfo failed`)**
   - **Location:** `backend/.env`, `backend/app/core/supabase.py` (`get_supabase_client`)
   - **Current Implementation:** Points to an inactive/non-resolving Supabase hostname; all DB endpoints fail with HTTP 500.
   - **Impact:** All persistence, officer operations, tracking, and demo clustering are non-functional until a live Supabase project URL/key is configured and `schema.sql` + `seed.sql` are applied.
   - **Recommended Fix:** Provision or restore the Supabase project, apply `schema.sql` and `seed.sql`, update `SUPABASE_URL` and `SUPABASE_KEY` in `backend/.env` (and delete or sync root `.env`), then run `seed_demo.py`.
2. **Local `.env` Files & Secret Exposure Risk**
   - **Location:** `rahath-master/.env`, `rahath-master/backend/.env`
   - **Current Implementation:** Plaintext `.env` files exist in both root and `backend/` containing real `GEMINI_API_KEY` and Supabase credentials; the nearest `.git` directory is on the parent Desktop (`c:\Users\soora\Desktop`), outside `rahath-master/`.
   - **Impact:** Accidental `git add` from Desktop or zipping `rahath-master/` exposes credentials; dual `.env` files also risk config drift.
   - **Recommended Fix:** Keep `.env` strictly in `backend/.env` (never zipped/committed), initialize git properly inside `rahath-master/`, and rotate `GEMINI_API_KEY` / Supabase keys if previously shared in archives.

### High
3. **Mixed `localhost` and `127.0.0.1` / Hardcoded API URLs**
   - **Location:** `OfficerDashboard.tsx` (L120, 126, 133), `IncidentDetailView.tsx` (L104), `ComplaintDetailModal.tsx` (L141, 150, 157, 162, 183, 210, 239, 264) vs `CitizenComplaintForm.tsx` (L36) & `CitizenTrackingView.tsx` (L54)
   - **Current Implementation:** Citizen views read `NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000"`, while Officer views hardcode `"http://127.0.0.1:8000"`.
   - **Impact:** Officer Command Center cannot work in any deployed environment (Vercel/Render) and fails if `NEXT_PUBLIC_API_BASE_URL` points elsewhere.
   - **Recommended Fix:** Create a shared `frontend/src/lib/api.ts` using `process.env.NEXT_PUBLIC_API_BASE_URL || "http://127.0.0.1:8000"` and add `frontend/.env.example` / `frontend/.env.local`.
4. **Silent API Failure in Officer Dashboard**
   - **Location:** `frontend/src/components/OfficerDashboard.tsx` (`fetchDashboardData`, lines 116–143)
   - **Current Implementation:** Checks `if (sRes.ok)` / `iRes.ok` / `cRes.ok` and logs `console.error` on exceptions, but never displays an error state when endpoints return HTTP 500.
   - **Impact:** Operators see all `0` KPIs and empty clusters, indistinguishable from a healthy empty database.
   - **Recommended Fix:** Surface an explicit API/database error banner with retry button when any dashboard fetch returns `!res.ok`.
5. **Write-on-Read SLA Synchronization Overhead**
   - **Location:** `backend/app/api/complaints.py` (`list_complaints`, line 366) & `backend/app/services/sla_service.py` (`evaluate_and_sync_complaint_sla`, lines 153–193)
   - **Current Implementation:** `GET /api/complaints?limit=100` loops through up to 100 complaints and issues synchronous Supabase `UPDATE` + `SELECT` + `INSERT` calls per newly breached complaint during a `GET` request.
   - **Impact:** High latency and DB load on dashboard refreshes; `GET` requests unexpectedly mutate DB state (and if demo timestamps are older than `now()`, opening the dashboard escalates every historical complaint).
   - **Recommended Fix:** Move SLA escalation persistence to a scheduled background job or batch update endpoint, keeping `GET` purely read-only.

### Medium
6. **Gemini Model Name & Warning-Log Mismatch**
   - **Location:** `backend/app/services/gemini_service.py` (lines 166, 172, 176, 183) and `backend/app/api/complaints.py` (line 172)
   - **Current Implementation:** Calls `model="gemini-3.6-flash"`, whereas exception log messages still say `"(gemini-2.0-flash) failed"`.
   - **Impact:** Misleading diagnostics during live failures.
   - **Recommended Fix:** Centralize `ANALYSIS_MODEL = "gemini-3.6-flash"` as a module constant and interpolate it into logs.
7. **Rule-Based AI Resolution Brief Generation**
   - **Location:** `backend/app/services/clustering_service.py` (`generate_ai_resolution_brief`, lines 84–123)
   - **Current Implementation:** Uses `if/elif` department keyword templates combined with extracted top words and first 3 raw quotes.
   - **Impact:** Briefs repeat fixed phrasing per department rather than true semantic root-cause synthesis across varied incidents.
   - **Recommended Fix:** Optionally synthesize incident briefs with Gemini (caching on `incidents.ai_brief`) while keeping the deterministic template as fallback.
8. **Missing Officer Coverage for Two Departments**
   - **Location:** `seed.sql` (lines 21–27) vs `departments` (lines 7–15)
   - **Current Implementation:** 8 departments are seeded, but only 6 officers exist (`Street Lighting` and `Parks & Environment` have no seeded officers).
   - **Impact:** Department-filtered assignment for those two departments would return an empty officer list.
   - **Recommended Fix:** Seed at least one active officer for `Street Lighting` and `Parks & Environment` in `seed.sql`.
9. **Officer Assignment Validation & Unfiltered Dropdown**
   - **Location:** `backend/app/api/complaints.py` (`assign_complaint`, lines 439–442) and `frontend/src/components/ComplaintDetailModal.tsx` (lines 602–610)
   - **Current Implementation:** Backend queries `officers` (`officer_res`) but never checks whether the officer exists or belongs to `assigned_department`. Frontend dropdown lists all officers irrespective of `selectedDept`.
   - **Impact:** Invalid or cross-department officer assignments succeed silently.
   - **Recommended Fix:** Validate officer existence/status in `assign_complaint` (or return 400/404) and filter or group the modal dropdown by `selectedDept`.
10. **`REOPENED` Status Lifecycle Gap**
    - **Location:** `backend/app/api/complaints.py` (`update_complaint_status`, lines 496–524), `OfficerDashboard.tsx` (L661–668), `ComplaintDetailModal.tsx` (L646–652)
    - **Current Implementation:** Backend allows `REOPENED` (matching `schema.sql`), but transitioning a `RESOLVED` complaint to `REOPENED` leaves `resolved_at` populated, and frontend status dropdowns omit `REOPENED`.
    - **Impact:** Reopened complaints retain stale `resolved_at` timestamps and cannot be reopened from the UI.
    - **Recommended Fix:** Clear `resolved_at = None` when transitioning to non-resolved statuses (e.g., `REOPENED`, `IN_PROGRESS`) and add `REOPENED` to frontend status selects.
11. **ESLint Errors (`14 errors, 22 warnings`) & Mobile Officer Layout Clipping**
    - **Location:** `frontend/src/components/*.tsx` (`OfficerDashboard.tsx`, `ComplaintDetailModal.tsx`, `CitizenTrackingView.tsx`, `AIAnalysisCard.tsx`, `CitizenComplaintForm.tsx`, `page.tsx`)
    - **Current Implementation:** `npm run lint` fails on `react-hooks/set-state-in-effect`, `@typescript-eslint/no-explicit-any`, and `react/no-unescaped-entities`. On `390x844` mobile, `OfficerDashboard.tsx` overflows horizontally and gets clipped by `overflow-x-hidden` in `page.tsx`.
    - **Impact:** CI lint gates fail and mobile officer views clip KPI cards and table headers.
    - **Recommended Fix:** Add `min-w-0` / `overflow-x-hidden` wrapping on `OfficerDashboard` grid/table containers and clean up ESLint errors/warnings.

### Low
12. **Hardcoded Officer Name `"Rajesh Kumar"` & Default Page Metadata**
    - **Location:** `OfficerDashboard.tsx` (line 222), `ComplaintDetailModal.tsx` (lines 128, 146, 244, 269), `frontend/src/app/layout.tsx` (lines 15–18)
    - **Current Implementation:** Officer identity is hardcoded to `"Rajesh Kumar"` and `<title>` is `"Create Next App"`. Also `page.tsx` footer still reads `"Phase 6: Officer Command Center & AI Resolution Brief"`.
    - **Recommended Fix:** Update `<title>`/`description` in `layout.tsx`, update footer/version labels, and allow selecting the active officer context.
13. **Git Repository Boundary Outside Project Folder**
    - **Location:** `c:\Users\soora\Desktop\.git`
    - **Current Implementation:** Running `git status` inside `rahath-master/` resolves to a parent Desktop git repository containing unrelated Desktop folders.
    - **Recommended Fix:** Initialize a dedicated `.git` repository inside `rahath-master/` (after ensuring `.env` is ignored and clean).

---

## 8. Final Verdict

**`PARTIALLY VERIFIED — SOME EXTERNAL DEPENDENCIES MISSING`**

**Evidence:**
- The **FastAPI backend** starts cleanly (`200 OK` on `/`, `/api/health`, `/docs`, `/openapi.json`), **CORS** passes for `localhost:3000` and `127.0.0.1:3000`, **Gemini LLM (`gemini-3.6-flash`)** and **Gemini Embeddings (`gemini-embedding-001`, 768-dim)** execute live and pass, and **SLA / Incident Intelligence** pure calculations pass.
- The **Next.js frontend** compiles (`tsc --noEmit` 0 errors, `next build` 0 errors) and renders both portals cleanly at `http://localhost:3000` with 0 React hydration or console asset errors.
- However, the **Supabase URL configured in `backend/.env` fails DNS resolution (`gaierror(11001, 'getaddrinfo failed')`)**, causing all database-backed API routes to return HTTP 500 and blocking end-to-end persistent functional workflows.

---

## 9. Recommended Next Steps (Not Yet Executed)

1. **Restore Database Connectivity (Immediate Blocker):**
   - Provide an active Supabase project's `SUPABASE_URL` and `SUPABASE_KEY` in `backend/.env`, execute `schema.sql` and `seed.sql` in Supabase SQL Editor, and verify with `backend/scripts/test_db.py` and `seed_demo.py`.
2. **Phase 9 — Morning Polish:**
   - Unify all 14 frontend API calls behind `NEXT_PUBLIC_API_BASE_URL` (fix the 12 hardcoded `127.0.0.1:8000` calls) and add `frontend/.env.example`.
   - Surface API error banners in `OfficerDashboard.tsx`, fix mobile `390px` horizontal clipping, fix the 14 ESLint errors, update `<title>` in `layout.tsx`, and add missing officers for `Street Lighting` & `Parks & Environment` in `seed.sql`.
   - Fix `REOPENED` clearing `resolved_at`, align `gemini_service.py` log messages with `gemini-3.6-flash`, and handle SLA escalation sync via batch/background rather than `GET` loops.
3. **Phase 10 — Rehearsal & Freeze:**
   - Initialize a clean Git repository inside `rahath-master/`, verify `.gitignore` excludes `.env` and `.env.local`, run full `test_phase3.py` through `test_phase7_sla.py` + `audit_incident_intelligence.py` against the restored Supabase DB, and confirm a timed browser walkthrough of the Ward 14 + Central Bus Stand demo flow.
4. **Deployment Readiness & Security:**
   - Rotate `GEMINI_API_KEY` and Supabase keys before hosting; configure `CORS_ORIGINS` for the production Vercel domain; add basic authentication/role separation before any public deployment.
