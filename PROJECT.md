# PROJECT.md — CivicAI (Hackathon Build)

> Read this file before starting any phase. It is the single source of truth for scope, stack, and decisions. If code and this file ever disagree, treat `schema.sql` and this file as authoritative over old conversation history or assumptions.

## What we're building
**CivicAI — AI-Powered Grievance Intelligence & Resolution System.**

Not just a complaint tracker. The core differentiator: instead of showing officers 500 individual complaints, the system clusters related complaints into a single detected **Incident**, scores its severity/trend, and generates an AI Resolution Brief so officers act on real-world problems, not a flooded inbox.

**Demo narrative (this is what we build toward):** citizen submits a water-outage complaint → AI detects it matches an existing cluster → dashboard shows "🚨 Water Supply Incident — Ward 14, 127 related complaints, severity CRITICAL, +310% in 48h" → officer opens the AI Resolution Brief (evidence + recommended action) → assigns → resolves → citizen sees status update.

## Priority hierarchy (do not violate)
- **P0 — must work, no exceptions:** citizen submit → Gemini structured analysis → stored in DB → officer dashboard → assign → status change → resolve → citizen tracking.
- **P1 — the differentiator, protect this time block:** semantic similarity → complaint clustering into Incidents → AI Resolution Brief → SLA + escalation.
- **P2 — only if P0/P1 done early:** admin analytics/charts, image upload, citizen feedback, reopen flow, search/filter polish.
- **P3 — do not build, Future Scope slide only:** fraud/message verification module, voice, multilingual, GIS, government API integration.

If time runs short: cut P2 first, then trim inside P0/P1 (e.g. drop sentiment analysis before dropping clustering). Never cut P0.

## Stack (decided, don't relitigate)
- **Frontend:** Next.js (App Router) + TypeScript + Tailwind + Recharts + Lucide icons
- **Backend:** Python + FastAPI + Pydantic v2 + Uvicorn
- **Database:** Supabase (managed Postgres) + pgvector extension — chosen over vanilla Postgres (zero setup time) and over MongoDB (data is relational: complaint → department → officer → incident → timeline; SLA/escalation queries are simpler in SQL)
- **AI:** Gemini API — structured JSON output for analysis, Gemini embeddings for similarity. TF-IDF/cosine similarity as a fallback if pgvector debugging threatens the clock — build the fallback proactively in Phase 4, not in a panic later.
- **Architecture:** modular monolith, not microservices.
- **Deployment:** Vercel (frontend), Render/Railway (backend), Supabase (DB).

## Database schema (source of truth — keep in sync with `schema.sql`)
- **complaints**: id, complaint_text, location, category, department, priority, severity, sentiment, summary, recommended_action, sla_hours, deadline, status, assigned_department, assigned_officer, incident_id, embedding, created_at, updated_at, resolved_at, escalation_status
- **incidents** *(new table — this is the cluster, the core differentiator)*: id, title, department, severity, status, complaint_count, first_seen, last_seen, location/ward, ai_brief (jsonb), trend_pct
- **departments**: id, name, description, default_sla
- **officers**: id, name, department, email, status
- **complaint_timeline**: id, complaint_id, action, description, actor, created_at

## AI output contract (backend must validate every field, never trust raw output)
```json
{
  "category": "...",
  "department": "...",
  "priority": "LOW | MEDIUM | HIGH | CRITICAL",
  "severity": 1-10,
  "sentiment": "POSITIVE | NEUTRAL | NEGATIVE | HIGHLY_NEGATIVE",
  "location": "...",
  "summary": "...",
  "recommended_action": "...",
  "sla_hours": 24,
  "reasoning": ["...", "...", "..."]
}
```
Rules: never invent missing info, only predefined categories/departments/priorities, numeric severity 1-10, officer can always override AI.

## Clustering logic (P1 core)
1. New complaint → generate embedding.
2. Cosine similarity search against existing complaints/incidents.
3. Threshold ≥0.85 → likely duplicate, attach to existing incident (increment complaint_count, update last_seen, recompute trend).
4. 0.70–0.85 → related, surface as "similar" but don't auto-merge.
5. <0.70 → unrelated, spawn new incident if none exists.
6. AI Resolution Brief regenerates on incident update: related count, trend %, common keywords/evidence, recommended action.

## API contract
```
POST   /api/complaints
GET    /api/complaints
GET    /api/complaints/{id}
POST   /api/complaints/{id}/analyze
GET    /api/complaints/{id}/similar
PATCH  /api/complaints/{id}/status
PATCH  /api/complaints/{id}/assign
POST   /api/complaints/{id}/resolve
POST   /api/complaints/{id}/escalate
GET    /api/incidents
GET    /api/incidents/{id}          # AI Resolution Brief
GET    /api/dashboard/stats
```

## SLA defaults
CRITICAL → 12h · HIGH → 48h · MEDIUM → 72h · LOW → 168h. `deadline = created_at + sla_hours`. Statuses: Within SLA / Approaching SLA / SLA Breached → Escalated.

## Demo reliability
- Cache the known-good AI response for the rehearsed demo complaint(s) as a fallback if Gemini is flaky live. Build this while inside the Gemini service code in Phase 3 — not as a last-minute panic add.
- Seed data: 20-30 complaints, ~15-20 of them a staggered-timestamp Ward 14 water-outage cluster (so the trend % is real, not fabricated), plus a few other-category duplicates for credibility.

## Explicitly not building
Fraud/message verification module, full admin analytics suite (unless P0+P1 finish early), voice, multilingual, GIS, image AI, real government API/Aadhaar integration, microservices, Kubernetes.

## Working agreement
- One phase = one focused agent session. Start each session with "read PROJECT.md and PROGRESS.md first."
- Test immediately after every phase (backend boot, frontend build, hit the API, run the actual flow) before moving to the next.
- Feature branches per phase; main only ever holds a working state.
- Update `PROGRESS.md` at the end of every phase — 2 minutes, non-negotiable.
