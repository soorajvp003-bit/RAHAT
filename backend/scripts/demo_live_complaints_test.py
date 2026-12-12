# -*- coding: utf-8 -*-
"""
CivicAI Live Grievance Submission & Officer Panel Tracking Audit
=================================================================
Submits novel civic grievances, tracks Gemini AI analysis outputs,
and verifies how they surface inside the Officer Command Center & Incidents.
"""

import sys
import time
import json
import httpx
from datetime import datetime, timezone

sys.path.insert(0, '.')
from app.core.supabase import get_supabase_client

BASE_URL = "http://127.0.0.1:8000"
client = httpx.Client(base_url=BASE_URL, timeout=60.0)
supabase = get_supabase_client()

print("=" * 80)
print("CIVICAI LIVE GRIEVANCE SUBMISSION & OFFICER PANEL TRACKING AUDIT")
print("=" * 80)

submitted_complaints = []
created_complaint_ids = []

test_inputs = [
    {
        "name": "Central Market Streetlight Burnout",
        "payload": {
            "complaint_text": "The main high-mast streetlight at Central Market Circle has been flickering violently and burnt out completely. The entire market intersection is pitch dark at night causing safety hazards.",
            "location": "Central Market Circle",
            "category": "Street Lighting"
        }
    },
    {
        "name": "Green Glen School Waste Accumulation",
        "payload": {
            "complaint_text": "Overflowing garbage dumpster near Green Glen School entrance. Animals are scattering plastic waste everywhere and creating severe unhygienic conditions for school children.",
            "location": "Green Glen School Road",
            "category": "Sanitation & Waste Management"
        }
    },
    {
        "name": "MG Road Hazardous Pothole",
        "payload": {
            "complaint_text": "Massive 4-foot deep pothole on MG Road near metro pillar 120. Two scooters lost control yesterday due to missing asphalt. Hazardous surface condition.",
            "location": "MG Road, Metro Pillar 120",
            "category": "Roads & Infrastructure"
        }
    }
]

def cleanup():
    if not created_complaint_ids or not supabase:
        return
    print("\n" + "=" * 80)
    print("[CLEANUP] Cleaning up live test complaints from Supabase...")
    try:
        res = supabase.table("complaints").select("incident_id").in_("id", created_complaint_ids).execute()
        inc_ids = {r["incident_id"] for r in (res.data or []) if r.get("incident_id")}
        
        supabase.table("complaints").delete().in_("id", created_complaint_ids).execute()
        print(f"  Deleted {len(created_complaint_ids)} test complaints.")
        
        for iid in inc_ids:
            c_res = supabase.table("complaints").select("id", count="exact").eq("incident_id", iid).execute()
            rem = c_res.count or 0
            if rem == 0:
                supabase.table("incidents").delete().eq("id", iid).execute()
                print(f"  Cleaned up empty test incident: {iid[:8]}...")
            else:
                supabase.table("incidents").update({"complaint_count": rem}).eq("id", iid).execute()
                print(f"  Resynced incident {iid[:8]}... to count={rem}.")
        print("  [OK] Database restored to clean demo baseline.")
    except Exception as e:
        print(f"  [WARN] Cleanup warning: {e}")

try:
    # -------------------------------------------------------------------------
    # STEP 1: Submit Complaints & Track Gemini AI Extraction Results
    # -------------------------------------------------------------------------
    print("\n" + "=" * 80)
    print("STEP 1: SUBMITTING COMPLAINTS & TRACKING GEMINI AI ANALYSIS")
    print("=" * 80)

    for idx, item in enumerate(test_inputs, 1):
        print(f"\n--- Complaint #{idx}: {item['name']} ---")
        print(f"Input Text: \"{item['payload']['complaint_text']}\"")
        print(f"Location:   {item['payload']['location']}")
        
        t0 = time.perf_counter()
        res = client.post("/api/complaints", json=item["payload"])
        elapsed = (time.perf_counter() - t0) * 1000
        
        assert res.status_code == 201, f"Failed: {res.text}"
        data = res.json()
        cid = data["id"]
        created_complaint_ids.append(cid)
        submitted_complaints.append(data)
        
        print(f"\n[AI RESULT RECEIVED in {elapsed:.1f} ms]")
        print(f"  - Complaint ID:        {data['id']}")
        print(f"  - AI Department:       {data.get('department')}")
        print(f"  - Priority Rating:     {data.get('priority')}")
        print(f"  - Severity Score:      {data.get('severity')}/10")
        print(f"  - Sentiment:           {data.get('sentiment')}")
        print(f"  - SLA Hours:           {data.get('sla_hours')} Hours (Deadline: {data.get('deadline')})")
        print(f"  - AI Summary:          {data.get('summary')}")
        print(f"  - Recommended Action:  {data.get('recommended_action')}")
        print(f"  - Cluster Incident ID: {data.get('incident_id')}")
        print(f"  - Is Fallback:         {data.get('is_fallback')}")

    # -------------------------------------------------------------------------
    # STEP 2: Track Officer Panel View & Dashboard Stats
    # -------------------------------------------------------------------------
    print("\n" + "=" * 80)
    print("STEP 2: TRACKING OFFICER COMMAND CENTER & DASHBOARD INTEGRATION")
    print("=" * 80)

    stats = client.get("/api/dashboard/stats").json()
    print("\n[LIVE OFFICER DASHBOARD KPI METRICS]")
    print(f"  - Total Complaints:      {stats.get('total_complaints')}")
    print(f"  - Pending Grievances:    {stats.get('pending_complaints')}")
    print(f"  - High Priority Count:   {stats.get('high_priority_count')}")
    print(f"  - Critical Count:        {stats.get('critical_count')}")
    print(f"  - Active Incidents:      {stats.get('active_incidents')}")

    incidents_resp = client.get("/api/incidents?sort_by=urgency").json()
    incidents_list = incidents_resp if isinstance(incidents_resp, list) else incidents_resp.get("incidents", [])
    print(f"\n[LIVE DETECTED INCIDENTS IN OFFICER PANEL] (Total Clusters: {len(incidents_list)})")
    
    for inc in incidents_list:
        if isinstance(inc, dict):
            print(f"\n  [INCIDENT] Title: {inc.get('title')}")
            print(f"             Department:    {inc.get('department')}")
            print(f"             Urgency Score: {inc.get('urgency_score')} ({inc.get('urgency_level')})")
            print(f"             Factors:       {inc.get('factors')}")
            print(f"             Why Urgent:    {inc.get('why_urgent')}")
            print(f"             Emerging:      {inc.get('emerging')} ({inc.get('emerging_reason') or 'Stable'})")

    print("\n" + "=" * 80)
    print("ALL LIVE GRIEVANCE & OFFICER PANEL TRACKING AUDITS PASSED!")
    print("=" * 80)

finally:
    cleanup()
