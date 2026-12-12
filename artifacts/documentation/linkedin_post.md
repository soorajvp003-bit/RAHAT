# CivicAI — LinkedIn Showcase Content (POST Framework)

**Structure:** Point · Opening · Substance · Thread  
**Scope Note:** Accurately distinguishes the original Smart India Hackathon (SIH) build from the recent environment restoration and verification work.

---

## 1. Main LinkedIn Post

**[P — Point]**  
Most grievance portals treat every complaint as an isolated ticket—even when twenty citizens on the same street are reporting the exact same broken water main. Turning unstructured citizen reports into grouped, prioritized incidents changes how public issues get triaged.

**[O — Opening]**  
I recently revisited **CivicAI**—an AI-powered grievance intelligence and resolution system built during a Smart India Hackathon project—to restore its database, verify the live AI pipeline, and audit how the architecture actually holds up end-to-end.

**[S — Substance]**  
Getting an older hackathon repository running again is always a reality check. After provisioning a fresh Supabase PostgreSQL instance with `pgvector`, restoring the schema (`schema.sql`) and seed data (`8` departments and `6` officers), and connecting the FastAPI backend and Next.js frontend locally, I walked through the real flow from intake to officer view:

- **Citizen Intake & Triage:** A citizen submits a plain-text complaint with an optional location and category hint. FastAPI persists it, logs a `COMPLAINT_CREATED` event, and sends it to Google Gemini (`gemini-3.6-flash`) for Pydantic-validated classification—producing a department assignment, priority (`LOW` to `CRITICAL`), numeric severity (`1–10`), sentiment, executive summary, recommended action, and SLA window (`12h–168h`).
- **Semantic Embeddings & Incident Association:** Alongside triage, `gemini-embedding-001` generates a `768`-dimensional vector stored in PostgreSQL (`pgvector` with an HNSW cosine index) so incoming complaints can be compared against existing ones and linked to an `Incident` record.
- **Traceability & Officer Command Center:** Every stage appends to `complaint_timeline`, giving citizens a live UUID tracker and officers a unified dashboard with KPI counts, incident cards, SLA countdowns, and action controls.

Revisiting the codebase also taught me what matters beyond demo day: catching technical debt like hardcoded local API URLs in parts of the officer UI, verifying where deterministic templates vs. live LLM calls are used, and clearly separating verified behavior from untested edge cases.

**[T — Thread]**  
Restoring and auditing an earlier build is one of the best ways to sharpen your engineering judgment—you see your past design decisions with fresh eyes. Swipe through the carousel below for real screenshots from the restored application, and feel free to share how you handle semantic deduplication or SLA tracking in your own projects.

#SoftwareEngineering #FastAPI #NextJS #PostgreSQL #pgvector #GoogleGemini #FullStackDevelopment #CivicTech #AIProjects

---

## 2. Suggested Opening Alternatives

1. **Architecture-first opening:**  
   "When I reopened our old Smart India Hackathon codebase for CivicAI, the original database was gone—so I rebuilt the Supabase + `pgvector` environment from scratch to verify what actually worked end-to-end."
2. **Problem-first opening:**  
   "If a water main bursts in a neighborhood, a standard complaint portal doesn't see one emergency—it sees dozens of separate tickets. That was the exact problem we tried to tackle with CivicAI."
3. **Engineering reflection opening:**  
   "Revisiting a hackathon project months later teaches you a lot about how cleanly your backend, schema, and frontend actually fit together. Here is what I found after restoring CivicAI locally."

---

## 3. Recommended Five-Image Sequence (`artifacts/linkedin/`)

1. **`01_project_cover.png`** — Project Cover: introduces CivicAI, the dual-portal concept, core stack (`Next.js 16`, `FastAPI`, `Gemini 3.6 Flash`, `Supabase + pgvector`), and a live Officer Command Center preview.
2. **`02_citizen_portal.png`** — Citizen Experience: shows the live grievance submission form and the instant UUID tracking confirmation card.
3. **`03_ai_analysis.png`** — AI Intelligence: showcases the live `Gemini Grievance Intelligence` card (`CRITICAL PRIORITY`, `8/10` severity, `Water Supply`, `12 Hours` SLA, executive summary, action, and diagnostic reasoning) + Pydantic contract.
4. **`04_incident_intelligence.png`** — Incident Intelligence: pairs the Incident Detail & 4-Factor Urgency view with the chronological `complaint_timeline` (`CITIZEN` → `CIVICAI_CLUSTERING` → `GEMINI_AI`).
5. **`05_officer_command_center.png`** — Officer Command Center: highlights the live Grievance Reports table, KPI bar, search/filters, and the Grievance Inspection & Operations modal with SLA countdowns and officer action panels.

---

## 4. Relevant Hashtags

`#SoftwareEngineering` `#FullStackDevelopment` `#FastAPI` `#NextJS` `#TypeScript` `#PostgreSQL` `#pgvector` `#GoogleGemini` `#CivicTech` `#SystemDesign` `#Python` `#Supabase`

---

## 5. LinkedIn Projects Section Description

**Title:** CivicAI — AI-Powered Grievance Intelligence & Resolution System

**Description:**  
Full-stack civic grievance management platform built with Next.js (App Router, TypeScript, Tailwind CSS), FastAPI (Python, Pydantic v2), Google Gemini API, and Supabase PostgreSQL with `pgvector`. Citizens submit grievances through a self-service portal and receive an instant tracking UUID, structured AI triage (department routing, priority, 1–10 severity, SLA window, recommended action, and reasoning), and a chronological audit timeline. The backend generates 768-dimensional text embeddings (`gemini-embedding-001`) indexed with `pgvector` HNSW cosine similarity (`match_complaints` RPC) with a TF-IDF fallback to associate related complaints into trackable Incident records. An Officer Command Center surfaces live KPIs, incident clusters with urgency scoring, SLA countdowns, and officer assignment/status/resolution workflows. *(Originally developed for Smart India Hackathon; database environment restored and core submission, AI triage, embedding, tracking, and dashboard workflows verified locally.)*
