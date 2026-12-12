# CivicAI — Technical Architecture

**Document Scope:** Verified directly against source files in `backend/app/`, `frontend/src/`, `schema.sql`, and `seed.sql`.

---

## 1. System Overview

CivicAI follows a **modular monolith** architecture separating a Next.js App Router client from a FastAPI REST API backed by Supabase (PostgreSQL + `pgvector`) and Google Gemini AI.

```text
+-------------------------------------------------------------------+
|                 Next.js 16 + React 19 + Tailwind CSS v4           |
|                     (http://localhost:3000)                       |
|  +-----------------------------+  +----------------------------+  |
|  | Citizen Grievance Portal    |  | Officer Command Center     |  |
|  | - CitizenComplaintForm      |  | - OfficerDashboard         |  |
|  | - CitizenTrackingView       |  | - IncidentDetailView       |  |
|  | - AIAnalysisCard            |  | - ComplaintDetailModal     |  |
|  +--------------+--------------+  +-------------+--------------+  |
+-----------------|-------------------------------|-----------------+
                  | HTTP/JSON (CORS enabled)      |
                  v                               v
+-------------------------------------------------------------------+
|                   FastAPI + Pydantic v2 + Uvicorn                 |
|                      (http://127.0.0.1:8000)                      |
|  Routers:                                                         |
|  - /api/complaints/*  (complaints.py)                             |
|  - /api/incidents/*   (incidents.py)                              |
|  - /api/dashboard/stats, /api/departments, /api/officers          |
|                                                                   |
|  Services:                                                        |
|  - gemini_service.py               -> Gemini LLM Triage           |
|  - embedding_service.py            -> 768-d Matryoshka Vectors    |
|  - similarity_service.py           -> pgvector RPC / TF-IDF       |
|  - clustering_service.py           -> Incident Merge/Spawn/Brief  |
|  - incident_intelligence_service.py-> 0-100 Urgency & Burst       |
|  - sla_service.py                  -> SLA Countdown & Escalation  |
+-------------------------+-----------------------+-----------------+
                          |                       |
                          v                       v
+-------------------------------+   +-------------------------------+
|       Google Gemini API       |   |    Supabase (PostgreSQL)      |
| - gemini-3.6-flash (JSON)     |   | - pgvector extension          |
| - gemini-embedding-001 (768d) |   | - HNSW vector_cosine_ops      |
+-------------------------------+   | - match_complaints() RPC      |
                                    | - 5 Relational Tables         |
                                    +-------------------------------+
```

---

## 2. Backend Request & AI Pipeline

1. **Complaint Ingestion (`POST /api/complaints` in `app/api/complaints.py`)**:
   - Validates `ComplaintCreateRequest` (`complaint_text` min 5 chars, optional `location`, `category`).
   - Inserts initial row (`status="SUBMITTED"`, `sla_hours=48`, `escalation_status="WITHIN_SLA"`).
   - Inserts `COMPLAINT_CREATED` event into `complaint_timeline`.
2. **Structured AI Triage (`app/services/gemini_service.py`)**:
   - Calls `gemini-3.6-flash` (`response_mime_type="application/json"`) via `google-genai` (with `google-generativeai` fallback).
   - Validates output via Pydantic `AIAnalysisResult`: maps `category` to the 8 predefined departments, enforces `priority` (`LOW | MEDIUM | HIGH | CRITICAL`), `severity` (`1–10`), `sentiment`, `sla_hours`, `summary`, `recommended_action`, and `reasoning`.
   - Updates the complaint row (`status="ANALYZED"`, `deadline = created_at + sla_hours`).
   - If Gemini is unavailable, a deterministic cached fallback activates **only** for the rehearsed Central Bus Stand street-lighting prompt; if analysis fails for any other prompt, embedding + clustering still execute independently.
3. **Semantic Embedding & Similarity (`embedding_service.py`, `similarity_service.py`)**:
   - Generates a `768`-dimension vector using `gemini-embedding-001` (`output_dimensionality=768`, Matryoshka truncation to stay within pgvector's 2000-dimension HNSW limit).
   - Queries `match_complaints(query_embedding, match_threshold, match_count, filter_department)` via Supabase RPC using cosine distance (`1 - (embedding <=> query_embedding)`).
   - Automatic fallback chain: `pgvector RPC` → `Python vector cosine` → `TF-IDF unigram+bigram cosine`.
4. **Incident Clustering (`clustering_service.py`)**:
   - `similarity >= 0.85`: Attaches complaint to the matching `Incident`, recalculates `complaint_count`, `max_severity`, timestamp-half `trend_pct`, and regenerates `ai_brief`.
   - `0.70 <= similarity < 0.85`: Flags `RELATED_COMPLAINTS_DETECTED` and spawns a separate `Incident`.
   - `< 0.70`: Spawns a new `Incident` (`INCIDENT_SPAWNED`).
5. **Incident Intelligence (`incident_intelligence_service.py`)**:
   - Computes dynamic `0–100` urgency score on `GET /api/incidents` and `GET /api/incidents/{id}`:
     - Severity (`40` pts max), Impact (`25` pts max, logarithmic curve), Trend (`15` pts max), Live SLA Risk (`20` pts max).
   - Evaluates emerging surge rules (`>=3` in 4h, `>=5` in 12h, or `<48h` age with `>=3` complaints and `>=50%` trend).
6. **SLA Evaluation (`sla_service.py`)**:
   - Computes `WITHIN_SLA`, `APPROACHING_SLA` (≤25% window remaining), `SLA_BREACHED`, `RESOLVED_WITHIN_SLA`, and `RESOLVED_OVERDUE`.
   - Syncs breached active complaints to `ESCALATED` and logs `COMPLAINT_ESCALATED`.

---

## 3. Database Schema & Relationships (`schema.sql`)

| Table | Key Columns | Relationships |
| :--- | :--- | :--- |
| `departments` | `id (PK)`, `name (UNIQUE)`, `description`, `default_sla` | Referenced logically by `complaints.department`, `officers.department`, `incidents.department`. |
| `officers` | `id (PK)`, `name`, `department`, `email (UNIQUE)`, `status` | Referenced logically by `complaints.assigned_officer`. |
| `incidents` | `id (PK)`, `title`, `department`, `severity (1–10)`, `status`, `complaint_count`, `first_seen`, `last_seen`, `location_ward`, `ai_brief (JSONB)`, `trend_pct` | 1-to-Many parent of `complaints` (`complaints.incident_id`). |
| `complaints` | `id (PK)`, `complaint_text`, `location`, `category`, `department`, `priority`, `severity`, `sentiment`, `summary`, `recommended_action`, `sla_hours`, `deadline`, `status`, `assigned_department`, `assigned_officer`, `incident_id (FK -> incidents.id ON DELETE SET NULL)`, `embedding vector(768)`, `escalation_status`, `created_at`, `updated_at`, `resolved_at` | Child of `incidents`; parent of `complaint_timeline`. Indexed by HNSW (`vector_cosine_ops`) + B-tree indexes. |
| `complaint_timeline` | `id (PK)`, `complaint_id (FK -> complaints.id ON DELETE CASCADE)`, `action`, `description`, `actor`, `created_at` | Chronological audit log for each complaint. |
