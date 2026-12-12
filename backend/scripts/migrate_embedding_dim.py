"""
Migration script: Update complaints.embedding from vector(768) to vector(3072)
and recreate the match_complaints RPC function for the new dimension.
Run this once against your live Supabase instance.
"""
import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv(".env")

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
client = create_client(SUPABASE_URL, SUPABASE_KEY)

# These SQL statements must be run via Supabase SQL editor or psycopg2 connection
# because the Supabase Python client doesn't support DDL via .rpc()
print("=" * 70)
print("CIVICAI DATABASE MIGRATION: embedding vector(768) -> vector(3072)")
print("=" * 70)
print()
print("Please run the following SQL in your Supabase SQL Editor:")
print("(Dashboard -> SQL Editor -> New Query)")
print()

sql = """
-- Step 1: Drop the existing HNSW index
DROP INDEX IF EXISTS idx_complaints_embedding_hnsw;

-- Step 2: Drop existing column and recreate with correct dimension
ALTER TABLE complaints DROP COLUMN IF EXISTS embedding;
ALTER TABLE complaints ADD COLUMN embedding vector(3072);

-- Step 3: Recreate HNSW index for 3072-dim cosine similarity
CREATE INDEX idx_complaints_embedding_hnsw
ON complaints USING hnsw (embedding vector_cosine_ops);

-- Step 4: Recreate match_complaints RPC with correct 3072 dim
CREATE OR REPLACE FUNCTION match_complaints (
  query_embedding vector(3072),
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
"""

print(sql)
print()
print("=" * 70)
print("After running this SQL, restart the backend and re-run test_phase4.py")
print("=" * 70)
