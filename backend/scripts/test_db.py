import os
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv

# Load environment from backend/.env
backend_dir = Path(__file__).resolve().parent.parent
env_path = backend_dir / ".env"
load_dotenv(dotenv_path=env_path)

supabase_url = os.getenv("SUPABASE_URL", "")
supabase_key = os.getenv("SUPABASE_KEY", "")

if not supabase_url or not supabase_key or "your-project" in supabase_url or "your-supabase" in supabase_key:
    print("=" * 70)
    print("WARNING / NOTICE: SUPABASE_URL or SUPABASE_KEY is missing or placeholder.")
    print(f"Please configure your credentials in: {env_path}")
    print("=" * 70)
    sys.exit(1)

print("Connecting to Supabase at:", supabase_url)

try:
    from supabase import create_client, Client
    client: Client = create_client(supabase_url, supabase_key)
except Exception as e:
    print(f"Failed to initialize Supabase client: {e}")
    sys.exit(1)

print("\n--- Testing Database Operations Across All 5 Tables ---\n")

test_id_suffix = str(uuid.uuid4())[:8]

try:
    # 1. Test Departments table
    print("1. Testing 'departments' table...")
    dept_name = f"Test Department {test_id_suffix}"
    insert_dept = client.table("departments").insert({
        "name": dept_name,
        "description": "Temporary test department for DB verification",
        "default_sla": 48
    }).execute()
    dept_id = insert_dept.data[0]["id"]
    print(f"   [OK] Inserted department: id={dept_id}, name={dept_name}")
    
    query_dept = client.table("departments").select("*").eq("id", dept_id).execute()
    assert len(query_dept.data) > 0, "Failed to query inserted department"
    print(f"   [OK] Queried department: {query_dept.data[0]['name']}")

    # 2. Test Officers table
    print("2. Testing 'officers' table...")
    officer_email = f"test.officer.{test_id_suffix}@civicai.gov.in"
    insert_officer = client.table("officers").insert({
        "name": f"Test Officer {test_id_suffix}",
        "department": dept_name,
        "email": officer_email,
        "status": "ACTIVE"
    }).execute()
    officer_id = insert_officer.data[0]["id"]
    print(f"   [OK] Inserted officer: id={officer_id}, email={officer_email}")
    
    query_officer = client.table("officers").select("*").eq("id", officer_id).execute()
    assert len(query_officer.data) > 0, "Failed to query inserted officer"
    print(f"   [OK] Queried officer: {query_officer.data[0]['name']}")

    # 3. Test Incidents table
    print("3. Testing 'incidents' table...")
    insert_incident = client.table("incidents").insert({
        "title": f"Test Water Leak Incident {test_id_suffix}",
        "department": dept_name,
        "severity": 8,
        "status": "OPEN",
        "complaint_count": 1,
        "location_ward": "Ward 14",
        "ai_brief": {"summary": "Pipe burst test", "action": "Dispatch emergency repair team"},
        "trend_pct": 150.0
    }).execute()
    incident_id = insert_incident.data[0]["id"]
    print(f"   [OK] Inserted incident: id={incident_id}, title={insert_incident.data[0]['title']}")
    
    query_incident = client.table("incidents").select("*").eq("id", incident_id).execute()
    assert len(query_incident.data) > 0, "Failed to query inserted incident"
    print(f"   [OK] Queried incident: {query_incident.data[0]['title']}, trend: {query_incident.data[0]['trend_pct']}%")

    # 4. Test Complaints table (including vector embedding slot)
    print("4. Testing 'complaints' table...")
    # 768-dim mock zero vector or sample vector
    mock_embedding = [0.0] * 768
    insert_complaint = client.table("complaints").insert({
        "complaint_text": f"Severe water shortage in Ward 14 since morning ({test_id_suffix})",
        "location": "Ward 14, Main Road",
        "category": "Water Supply",
        "department": dept_name,
        "priority": "HIGH",
        "severity": 8,
        "sentiment": "HIGHLY_NEGATIVE",
        "summary": "Water outage reported",
        "recommended_action": "Inspect pipeline valve",
        "sla_hours": 24,
        "status": "SUBMITTED",
        "incident_id": incident_id,
        "embedding": mock_embedding,
        "escalation_status": "WITHIN_SLA"
    }).execute()
    complaint_id = insert_complaint.data[0]["id"]
    print(f"   [OK] Inserted complaint: id={complaint_id}")
    
    query_complaint = client.table("complaints").select("*").eq("id", complaint_id).execute()
    assert len(query_complaint.data) > 0, "Failed to query inserted complaint"
    print(f"   [OK] Queried complaint: text='{query_complaint.data[0]['complaint_text'][:40]}...', priority={query_complaint.data[0]['priority']}")

    # 5. Test Complaint Timeline table
    print("5. Testing 'complaint_timeline' table...")
    insert_timeline = client.table("complaint_timeline").insert({
        "complaint_id": complaint_id,
        "action": "COMPLAINT_CREATED",
        "description": "Complaint successfully registered in the system",
        "actor": "CITIZEN"
    }).execute()
    timeline_id = insert_timeline.data[0]["id"]
    print(f"   [OK] Inserted complaint timeline entry: id={timeline_id}")
    
    query_timeline = client.table("complaint_timeline").select("*").eq("id", timeline_id).execute()
    assert len(query_timeline.data) > 0, "Failed to query timeline entry"
    print(f"   [OK] Queried timeline: action={query_timeline.data[0]['action']}, actor={query_timeline.data[0]['actor']}")

    # Cleanup test records
    print("\n--- Cleaning up temporary test rows ---")
    client.table("complaint_timeline").delete().eq("id", timeline_id).execute()
    client.table("complaints").delete().eq("id", complaint_id).execute()
    client.table("incidents").delete().eq("id", incident_id).execute()
    client.table("officers").delete().eq("id", officer_id).execute()
    client.table("departments").delete().eq("id", dept_id).execute()
    print("   [OK] Temporary test rows removed.")

    print("\nSUCCESS: All 5 tables verified successfully against live database!")

except Exception as ex:
    print(f"\nERROR during database verification: {ex}")
    sys.exit(1)
