-- ============================================================================
-- CivicAI Database Schema (schema.sql)
-- Supabase Postgres with pgvector extension
-- ============================================================================

-- 1. Enable Extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "vector";

-- 2. Departments Table
CREATE TABLE IF NOT EXISTS departments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT UNIQUE NOT NULL,
    description TEXT,
    default_sla INTEGER NOT NULL DEFAULT 48,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. Officers Table
CREATE TABLE IF NOT EXISTS officers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    department TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    status TEXT NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'ON_LEAVE', 'INACTIVE')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. Incidents Table (The cluster entity - Core Differentiator)
CREATE TABLE IF NOT EXISTS incidents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title TEXT NOT NULL,
    department TEXT NOT NULL,
    severity INTEGER NOT NULL DEFAULT 5 CHECK (severity BETWEEN 1 AND 10),
    status TEXT NOT NULL DEFAULT 'OPEN' CHECK (status IN ('OPEN', 'INVESTIGATING', 'ACTION_TAKEN', 'RESOLVED', 'CLOSED')),
    complaint_count INTEGER NOT NULL DEFAULT 1,
    first_seen TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_seen TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    location_ward TEXT,
    ai_brief JSONB,
    trend_pct NUMERIC(6, 2) DEFAULT 0.00,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 5. Complaints Table
CREATE TABLE IF NOT EXISTS complaints (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    complaint_text TEXT NOT NULL,
    location TEXT,
    category TEXT,
    department TEXT,
    priority TEXT CHECK (priority IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
    severity INTEGER CHECK (severity BETWEEN 1 AND 10),
    sentiment TEXT CHECK (sentiment IN ('POSITIVE', 'NEUTRAL', 'NEGATIVE', 'HIGHLY_NEGATIVE')),
    summary TEXT,
    recommended_action TEXT,
    sla_hours INTEGER DEFAULT 48,
    deadline TIMESTAMPTZ,
    status TEXT NOT NULL DEFAULT 'SUBMITTED' CHECK (status IN ('SUBMITTED', 'ANALYZED', 'ASSIGNED', 'IN_PROGRESS', 'RESOLVED', 'CLOSED', 'REOPENED')),
    assigned_department TEXT,
    assigned_officer TEXT,
    incident_id UUID REFERENCES incidents(id) ON DELETE SET NULL,
    embedding vector(768), -- gemini-embedding-001 truncated to 768 via Matryoshka (HNSW max=2000)
    escalation_status TEXT NOT NULL DEFAULT 'WITHIN_SLA' CHECK (escalation_status IN ('WITHIN_SLA', 'APPROACHING_SLA', 'SLA_BREACHED', 'ESCALATED')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    resolved_at TIMESTAMPTZ
);

-- 6. Complaint Timeline Table
CREATE TABLE IF NOT EXISTS complaint_timeline (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    complaint_id UUID NOT NULL REFERENCES complaints(id) ON DELETE CASCADE,
    action TEXT NOT NULL,
    description TEXT NOT NULL,
    actor TEXT NOT NULL DEFAULT 'SYSTEM',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 7. Performance & Vector Indexes
CREATE INDEX IF NOT EXISTS idx_complaints_incident_id ON complaints(incident_id);
CREATE INDEX IF NOT EXISTS idx_complaints_status ON complaints(status);
CREATE INDEX IF NOT EXISTS idx_complaints_department ON complaints(department);
CREATE INDEX IF NOT EXISTS idx_complaints_created_at ON complaints(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_incidents_status ON incidents(status);
CREATE INDEX IF NOT EXISTS idx_incidents_department ON incidents(department);
CREATE INDEX IF NOT EXISTS idx_incidents_created_at ON incidents(created_at DESC);

-- Vector similarity index (HNSW for fast cosine distance matching)
CREATE INDEX IF NOT EXISTS idx_complaints_embedding_hnsw 
ON complaints USING hnsw (embedding vector_cosine_ops);

-- 8. Vector Cosine Similarity Search RPC Function
CREATE OR REPLACE FUNCTION match_complaints (
  query_embedding vector(768),
  match_threshold float DEFAULT 0.70,
  match_count int DEFAULT 10,
  filter_department text DEFAULT NULL
)
RETURNS TABLE (
  id UUID,
  complaint_text TEXT,
  location TEXT,
  category TEXT,
  department TEXT,
  priority TEXT,
  severity INTEGER,
  status TEXT,
  incident_id UUID,
  created_at TIMESTAMPTZ,
  similarity float
)
LANGUAGE plpgsql
AS $$
BEGIN
  RETURN QUERY
  SELECT
    complaints.id,
    complaints.complaint_text,
    complaints.location,
    complaints.category,
    complaints.department,
    complaints.priority,
    complaints.severity,
    complaints.status,
    complaints.incident_id,
    complaints.created_at,
    1 - (complaints.embedding <=> query_embedding) AS similarity
  FROM complaints
  WHERE complaints.embedding IS NOT NULL
    AND (filter_department IS NULL OR complaints.department = filter_department)
    AND 1 - (complaints.embedding <=> query_embedding) >= match_threshold
  ORDER BY complaints.embedding <=> query_embedding
  LIMIT match_count;
END;
$$;

