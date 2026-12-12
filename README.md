# RAHAT
### Redressal and Assistance Hub for Accountable Tracking

**An AI-powered grievance intelligence and resolution system.**

RAHAT is designed to make public grievance management more intelligent and efficient by combining AI-powered complaint analysis, semantic similarity, incident intelligence, and administrative tracking.

The platform connects citizens and administrative officers through a unified grievance management workflow.

---

## Project Overview

Traditional grievance management systems can struggle with complaint categorization, identifying related complaints, prioritizing urgent issues, and maintaining transparent tracking.

RAHAT addresses these challenges through an integrated platform that supports:

- Citizen grievance submission and tracking.
- AI-assisted complaint analysis and classification.
- Automated department recommendations.
- Semantic similarity detection between complaints.
- Incident association and clustering.
- SLA monitoring and escalation tracking.
- An administrative Officer Command Center.

## Key Features

### 1. Citizen Grievance Portal
- Submit complaints through a citizen-facing interface.
- Receive complaint tracking information.
- Follow complaint progress through a timeline.

### 2. AI-Powered Complaint Intelligence
- Complaint classification and analysis.
- Priority and severity assessment.
- Sentiment analysis.
- Department recommendation.

### 3. Semantic Similarity and Incident Intelligence
- Generate semantic embeddings for complaints.
- Identify similar grievances.
- Associate related complaints with incidents.
- Support incident-level analysis.

### 4. Officer Command Center
- Centralized complaint management.
- Incident monitoring.
- Complaint and incident details.
- Administrative workflow support.

### 5. SLA Monitoring
- Monitor grievance resolution timelines.
- Track SLA status.
- Support escalation workflows.

---

## Technology Stack

| Component | Technologies |
|---|---|
| Frontend | Next.js, React, TypeScript |
| Styling | Tailwind CSS |
| Backend | Python, FastAPI |
| Data validation | Pydantic |
| Database | Supabase PostgreSQL |
| Vector search | pgvector |
| AI integration | Google Gemini API |
| API server | Uvicorn |

---

## System Architecture

```text
                 CITIZEN PORTAL
                       |
                       v
                 NEXT.JS FRONTEND
                       |
                       v
                  FASTAPI BACKEND
                       |
          +------------+------------+
          |            |            |
          v            v            v
      GEMINI AI    EMBEDDING    SLA SERVICE
      ANALYSIS      SERVICE
          |            |
          |            v
          |      SIMILARITY SEARCH
          |            |
          |            v
          |      INCIDENT CLUSTERING
          |            |
          +------------+
                       |
                       v
                SUPABASE DATABASE
                 PostgreSQL
                   pgvector
                       |
                       v
              OFFICER COMMAND CENTER
```

---

## Repository Structure

```text
RAHAT/
|
|-- backend/
|   |-- app/
|   |   |-- api/
|   |   |-- core/
|   |   |-- schemas/
|   |   |-- services/
|   |   |-- main.py
|   |
|   |-- scripts/
|   |-- requirements.txt
|   |-- .env.example
|
|-- frontend/
|   |-- public/
|   |-- src/
|   |-- package.json
|   |-- package-lock.json
|
|-- artifacts/
|   |-- documentation/
|   |-- rahat_linkedin/
|
|-- schema.sql
|-- seed.sql
|-- .gitignore
|-- README.md
```

---

## Getting Started

### Prerequisites

Install the following:

- Python 3.10 or later.
- Node.js and npm.
- A Supabase project.
- A Google Gemini API key.

### 1. Clone the Repository

```bash
git clone https://github.com/soorajvp003-bit/RAHAT.git
cd RAHAT
```

### 2. Configure the Database

1. Create a Supabase project.
2. Open the Supabase SQL Editor.
3. Execute `schema.sql`.
4. Execute `seed.sql`.

These scripts establish the database structure and initial reference data.

### 3. Configure the Backend

```bash
cd backend
python -m venv venv
```

Activate the environment on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file using `.env.example` as the reference.

Configure the required environment variables:

- `SUPABASE_URL`
- `SUPABASE_KEY`
- `GEMINI_API_KEY`
- `PORT`
- `ENVIRONMENT`
- `CORS_ORIGINS`

**Important:** Never commit your `.env` file or publish API keys.

Start the backend:

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Backend API documentation:

http://127.0.0.1:8000/docs

### 4. Configure the Frontend

Open a separate terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the application:

http://localhost:3000

---

## Database

RAHAT uses Supabase PostgreSQL with pgvector for storing and searching complaint embeddings.

The database supports:

- Complaint records.
- Department information.
- Officer information.
- Incident records.
- Complaint timeline events.
- Vector-based similarity search.

The SQL setup is provided in:

- `schema.sql`
- `seed.sql`

---

## Project Screenshots

### Citizen Portal

![RAHAT Citizen Portal](artifacts/rahat_linkedin/01_RAHAT_Citizen_Portal.png)

### AI Analysis

![RAHAT AI Analysis](artifacts/rahat_linkedin/02_RAHAT_AI_Analysis.png)

### Officer Command Center

![RAHAT Officer Command Center](artifacts/rahat_linkedin/03_RAHAT_Officer_Command_Center.png)

### Incident Intelligence

![RAHAT Incident Intelligence](artifacts/rahat_linkedin/04_RAHAT_Incident_Intelligence.png)

### Complaint Timeline

![RAHAT Complaint Timeline](artifacts/rahat_linkedin/05_RAHAT_Complaint_Timeline.png)

---

## Development and Verification

The application was restored and reconnected to a new Supabase project after its original hackathon development.

Core workflows were subsequently tested, including citizen complaint submission, AI-assisted analysis, officer-side complaint visibility, incident association, and complaint timeline tracking.

This repository represents the restored RAHAT project. Performance claims and evaluation metrics should be interpreted only alongside their documented evaluation methodology.

---

## Hackathon Background

RAHAT originated as a project developed during the Smart India Hackathon (SIH) internal qualification round.

The initial solution was developed under a 24-hour hackathon constraint. The project was subsequently revisited, restored, and rebranded as RAHAT.

---

## Team

Developed collaboratively by:

- Sooraj
- Pranav
- Ummer
- Vinayak
- Niranjana
- Sanjay

---

## License

No open-source license has been selected yet. All rights are reserved by the respective project contributors unless a license is added to this repository.
