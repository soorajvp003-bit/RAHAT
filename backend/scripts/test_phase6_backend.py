import httpx
import json
import sys
sys.path.insert(0, '.')
from app.core.supabase import get_supabase_client
from app.services.clustering_service import (
    calculate_incident_trend,
    generate_ai_resolution_brief
)

client = httpx.Client(base_url="http://127.0.0.1:8000", timeout=30.0)
supabase = get_supabase_client()

print("=" * 70)
print("CIVICAI PHASE 6: BACKEND API VERIFICATION")
print("=" * 70)

created_test_cids = []
touched_incident_ids = set()

def teardown():
    if not created_test_cids or not supabase:
        return
    print("\n[TEARDOWN] Cleaning up Phase 6 test complaints...")
    try:
        supabase.table("complaints").delete().in_("id", created_test_cids).execute()
        print(f"  Deleted {len(created_test_cids)} test complaints.")
        for inc_id in touched_incident_ids:
            count_res = supabase.table("complaints").select("id", count="exact").eq("incident_id", inc_id).execute()
            if (count_res.count or 0) == 0:
                supabase.table("incidents").delete().eq("id", inc_id).execute()
                print(f"  Cleaned up empty test incident: {inc_id[:8]}...")
            else:
                # Resync incident
                comp_res = supabase.table("complaints")\
                    .select("id, complaint_text, location, severity, created_at")\
                    .eq("incident_id", inc_id)\
                    .order("created_at", desc=False)\
                    .execute()
                remaining = comp_res.data or []
                dates = sorted([c["created_at"] for c in remaining if c.get("created_at")])
                trend_pct = calculate_incident_trend(remaining)
                inc_row = supabase.table("incidents").select("*").eq("id", inc_id).execute().data[0]
                brief = generate_ai_resolution_brief(
                    department=inc_row.get("department", "General"),
                    location_ward=inc_row.get("location_ward"),
                    complaints=remaining,
                    trend_pct=trend_pct
                )
                supabase.table("incidents").update({
                    "complaint_count": len(remaining),
                    "first_seen": dates[0] if dates else inc_row["first_seen"],
                    "last_seen": dates[-1] if dates else inc_row["last_seen"],
                    "trend_pct": trend_pct,
                    "ai_brief": brief
                }).eq("id", inc_id).execute()
    except Exception as e:
        print(f"  [WARN] Teardown error: {e}")

try:
    # 1. Health check
    res_h = client.get("/api/health")
    assert res_h.status_code == 200, f"Health check failed: {res_h.text}"
    print("[OK] Health check passed.")

    # 2. Dashboard stats
    res_stats = client.get("/api/dashboard/stats")
    assert res_stats.status_code == 200, f"Dashboard stats failed: {res_stats.text}"
    stats = res_stats.json()
    print("\n[OK] Dashboard Stats:")
    print(f"  Total Complaints:   {stats['total_complaints']}")
    print(f"  Pending:            {stats['pending']}")
    print(f"  In Progress:        {stats['in_progress']}")
    print(f"  Resolved:           {stats['resolved']}")
    print(f"  High Priority:      {stats['high_priority']}")
    print(f"  Critical:           {stats['critical']}")
    print(f"  Total Incidents:    {stats['total_incidents']}")
    print(f"  Active Incidents:   {stats['active_incidents']}")
    print(f"  Departments Count:  {stats['departments_count']}")
    print(f"  Officers Count:     {stats['officers_count']}")

    assert stats["total_complaints"] >= 20, f"Expected >= 20 complaints, got {stats['total_complaints']}"
    assert stats["total_incidents"] >= 4, f"Expected >= 4 incidents, got {stats['total_incidents']}"

    # 3. Departments & Officers
    res_dept = client.get("/api/departments")
    assert res_dept.status_code == 200
    depts = res_dept.json()
    print(f"\n[OK] Departments list returned {len(depts)} departments.")
    assert len(depts) >= 8

    res_off = client.get("/api/officers")
    assert res_off.status_code == 200
    officers = res_off.json()
    print(f"[OK] Officers list returned {len(officers)} officers.")
    assert len(officers) >= 6

    # 4. Incidents list & Water Incident Detail
    res_inc = client.get("/api/incidents")
    assert res_inc.status_code == 200
    incidents = res_inc.json()["incidents"]
    print(f"\n[OK] Incidents list returned {len(incidents)} incidents.")

    water_incidents = [i for i in incidents if "Ward 14" in i.get("title", "") or i.get("department") == "Water Supply"]
    assert len(water_incidents) > 0, "No water incidents found"
    water_inc = max(water_incidents, key=lambda i: i.get("complaint_count", 0))
    water_inc_id = water_inc["id"]

    res_water_detail = client.get(f"/api/incidents/{water_inc_id}")
    assert res_water_detail.status_code == 200
    water_detail = res_water_detail.json()
    print(f"\n[OK] Ward 14 Water Incident Detail (ID: {water_inc_id}):")
    print(f"  Title:            {water_detail['title']}")
    print(f"  Department:       {water_detail['department']}")
    print(f"  Complaint Count:  {water_detail['complaint_count']}")
    print(f"  Trend %:          {water_detail['trend_pct']}%")
    print(f"  Attached items:   {len(water_detail.get('complaints', []))}")
    brief = water_detail.get("ai_brief") or {}
    print(f"  Brief Keywords:   {brief.get('common_keywords', [])}")
    print(f"  Brief Action:     {brief.get('recommended_action')}")

    assert len(water_detail.get("complaints", [])) >= 15, "Water incident has fewer than 15 complaints attached"

    # 5. Create a dedicated test complaint for testing the lifecycle
    # (prevents mutating persistent Phase 5 seed complaints)
    res_create = client.post("/api/complaints", json={
        "complaint_text": "Phase 6 Lifecycle Test: Main valve leakage causing water supply interruption in Ward 14.",
        "location": "Ward 14",
        "category": "Water Supply"
    })
    assert res_create.status_code == 201, f"Failed to create test complaint: {res_create.text}"
    test_comp = res_create.json()
    target_cid = test_comp["id"]
    created_test_cids.append(target_cid)
    if test_comp.get("incident_id"):
        touched_incident_ids.add(test_comp["incident_id"])

    # 6. Complaint Detail View & Similar Complaints
    res_comp = client.get(f"/api/complaints/{target_cid}")
    assert res_comp.status_code == 200
    comp_data = res_comp.json()
    print(f"\n[OK] Single Complaint Detail (ID: {target_cid[:8]}...):")
    print(f"  Status:           {comp_data['status']}")
    print(f"  Text:             {comp_data['complaint_text'][:60]}...")
    print(f"  Timeline items:   {len(comp_data.get('timeline', []))}")

    res_sim = client.get(f"/api/complaints/{target_cid}/similar")
    assert res_sim.status_code == 200
    sim_data = res_sim.json()
    print(f"[OK] Similar complaints for {target_cid[:8]}...: {sim_data['total_matches']} matches found")

    # 7. Officer Assignment (PATCH /assign)
    print("\n[TEST] Assigning complaint...")
    assign_payload = {
        "assigned_department": "Water Supply",
        "assigned_officer": "Rajesh Kumar",
        "notes": "Urgent dispatch to Ward 14 feeder line."
    }
    res_assign = client.patch(f"/api/complaints/{target_cid}/assign", json=assign_payload)
    assert res_assign.status_code == 200, f"Assign failed: {res_assign.text}"
    assigned_data = res_assign.json()
    assert assigned_data["assigned_department"] == "Water Supply"
    assert assigned_data["assigned_officer"] == "Rajesh Kumar"
    assert assigned_data["status"] == "ASSIGNED"
    print(f"  [OK] Assigned successfully: Officer={assigned_data['assigned_officer']}, Status={assigned_data['status']}")

    # 8. Status transition to IN_PROGRESS (PATCH /status)
    print("\n[TEST] Transitioning status to IN_PROGRESS...")
    status_payload = {
        "status": "IN_PROGRESS",
        "notes": "Inspection crew arrived at Ward 14 main pump house."
    }
    res_status = client.patch(f"/api/complaints/{target_cid}/status", json=status_payload)
    assert res_status.status_code == 200, f"Status update failed: {res_status.text}"
    status_data = res_status.json()
    assert status_data["status"] == "IN_PROGRESS"
    print(f"  [OK] Status updated to {status_data['status']}")

    # 9. Resolution (POST /resolve)
    print("\n[TEST] Resolving complaint...")
    resolve_payload = {
        "resolution_notes": "Main 450mm feeder pipeline repaired and valve reopened. Pressure restored across Ward 14.",
        "officer_name": "Rajesh Kumar"
    }
    res_resolve = client.post(f"/api/complaints/{target_cid}/resolve", json=resolve_payload)
    assert res_resolve.status_code == 200, f"Resolve failed: {res_resolve.text}"
    resolve_data = res_resolve.json()
    assert resolve_data["status"] == "RESOLVED"
    assert resolve_data["resolved_at"] is not None
    print(f"  [OK] Complaint resolved at {resolve_data['resolved_at']}")

    # 10. Verify Citizen Tracking Timeline persistence
    res_track = client.get(f"/api/complaints/{target_cid}")
    assert res_track.status_code == 200
    final_track = res_track.json()
    timeline = final_track.get("timeline", [])
    print(f"\n[OK] Final Timeline for Citizen Tracking ({len(timeline)} events):")
    for t in timeline:
        print(f"  - [{t['action']}] by {t['actor']}: {t['description'][:70]}...")

    actions = [t["action"] for t in timeline]
    assert "COMPLAINT_ASSIGNED" in actions, "Missing COMPLAINT_ASSIGNED timeline event"
    assert "STATUS_UPDATED" in actions, "Missing STATUS_UPDATED timeline event"
    assert "COMPLAINT_RESOLVED" in actions, "Missing COMPLAINT_RESOLVED timeline event"

    print("\n" + "=" * 70)
    print("ALL PHASE 6 BACKEND TESTS PASSED WITH 100% SUCCESS!")
    print("=" * 70)

finally:
    teardown()
