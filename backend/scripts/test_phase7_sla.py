import httpx
import json
import time
from datetime import datetime, timezone, timedelta
import sys
sys.path.insert(0, '.')
from app.core.supabase import get_supabase_client
from app.services.sla_service import compute_sla_state

client = httpx.Client(base_url="http://127.0.0.1:8000", timeout=30.0)
supabase = get_supabase_client()

print("=" * 75)
print("CIVICAI PHASE 7: SLA + ESCALATION TEST SUITE")
print("=" * 75)

test_complaint_ids = []
touched_incident_ids = set()

def teardown():
    if not test_complaint_ids or not supabase:
        return
    print("\n[TEARDOWN] Cleaning up Phase 7 test complaints...")
    try:
        supabase.table("complaints").delete().in_("id", test_complaint_ids).execute()
        print(f"  Deleted {len(test_complaint_ids)} test complaints.")
        for inc_id in touched_incident_ids:
            count_res = supabase.table("complaints").select("id", count="exact").eq("incident_id", inc_id).execute()
            if (count_res.count or 0) == 0:
                supabase.table("incidents").delete().eq("id", inc_id).execute()
                print(f"  Cleaned up empty test incident: {inc_id[:8]}...")
    except Exception as e:
        print(f"  [WARN] Teardown error: {e}")

try:
    # =========================================================================
    # TEST A: Within SLA (> 25% SLA time remaining)
    # =========================================================================
    print("\n[TEST A] Submitting fresh complaint for Within SLA test...")
    now = datetime.now(timezone.utc)
    res_a = client.post("/api/complaints", json={
        "complaint_text": "Pothole on service lane causing minor traffic slowing.",
        "location": "Sector 4",
        "category": "Roads & Infrastructure"
    })
    assert res_a.status_code == 201, f"Failed: {res_a.text}"
    c_a = res_a.json()
    c_a_id = c_a["id"]
    test_complaint_ids.append(c_a_id)
    if c_a.get("incident_id"):
        touched_incident_ids.add(c_a["incident_id"])

    # Check SLA state via GET /api/complaints/{id}
    res_a_get = client.get(f"/api/complaints/{c_a_id}")
    assert res_a_get.status_code == 200
    comp_a_detail = res_a_get.json()
    sla_a = comp_a_detail.get("sla_metrics") or {}

    print(f"  ID: {c_a_id[:8]}... | SLA Hours: {comp_a_detail.get('sla_hours')}h")
    print(f"  SLA State: {sla_a.get('sla_state')} | Escalation: {comp_a_detail.get('escalation_status')}")
    print(f"  Time Remaining: {sla_a.get('time_remaining_formatted')}")

    assert sla_a.get("sla_state") == "WITHIN_SLA", f"Expected WITHIN_SLA, got {sla_a.get('sla_state')}"
    assert comp_a_detail.get("escalation_status") == "WITHIN_SLA"
    assert sla_a.get("is_escalated") is False
    assert sla_a.get("is_overdue") is False
    print("  [OK] TEST A PASSED: Fresh complaint correctly scored WITHIN_SLA.")

    # =========================================================================
    # TEST B: Approaching SLA (<= 25% SLA time remaining)
    # =========================================================================
    print("\n[TEST B] Testing Approaching SLA (within final 25% of SLA window)...")
    # Set created_at to 40 hours ago for a 48h SLA complaint (8h / 48h = 16.6% remaining <= 25%)
    created_40h_ago = now - timedelta(hours=40)
    deadline_8h_future = now + timedelta(hours=8)
    
    supabase.table("complaints").update({
        "created_at": created_40h_ago.isoformat(),
        "deadline": deadline_8h_future.isoformat(),
        "sla_hours": 48,
        "escalation_status": "WITHIN_SLA"
    }).eq("id", c_a_id).execute()

    res_b_get = client.get(f"/api/complaints/{c_a_id}")
    assert res_b_get.status_code == 200
    comp_b_detail = res_b_get.json()
    sla_b = comp_b_detail.get("sla_metrics") or {}

    print(f"  SLA State: {sla_b.get('sla_state')} | Escalation: {comp_b_detail.get('escalation_status')}")
    print(f"  Time Remaining: {sla_b.get('time_remaining_formatted')} ({sla_b.get('percentage_remaining')}%)")

    assert sla_b.get("sla_state") == "APPROACHING_SLA", f"Expected APPROACHING_SLA, got {sla_b.get('sla_state')}"
    assert sla_b.get("is_escalated") is False
    print("  [OK] TEST B PASSED: Complaint in final 25% window correctly flagged APPROACHING_SLA.")

    # =========================================================================
    # TEST C: Breached SLA & Auto-Escalation
    # =========================================================================
    print("\n[TEST C] Testing Breached SLA & Autonomous Escalation...")
    # Force deadline 5 hours into the past
    created_60h_ago = now - timedelta(hours=60)
    deadline_past = now - timedelta(hours=5)

    supabase.table("complaints").update({
        "created_at": created_60h_ago.isoformat(),
        "deadline": deadline_past.isoformat(),
        "sla_hours": 48,
        "escalation_status": "WITHIN_SLA"
    }).eq("id", c_a_id).execute()

    # Querying complaint should trigger dynamic breach detection and auto-escalate in DB
    res_c_get = client.get(f"/api/complaints/{c_a_id}")
    assert res_c_get.status_code == 200
    comp_c_detail = res_c_get.json()
    sla_c = comp_c_detail.get("sla_metrics") or {}

    print(f"  SLA State: {sla_c.get('sla_state')} | Escalation: {comp_c_detail.get('escalation_status')}")
    print(f"  Overdue info: {sla_c.get('time_remaining_formatted')}")
    print(f"  Timeline events: {len(comp_c_detail.get('timeline', []))}")

    assert sla_c.get("sla_state") == "SLA_BREACHED", f"Expected SLA_BREACHED, got {sla_c.get('sla_state')}"
    assert comp_c_detail.get("escalation_status") in ("ESCALATED", "SLA_BREACHED")
    assert sla_c.get("is_escalated") is True
    assert sla_c.get("is_overdue") is True

    # Confirm timeline event was created for SLA escalation
    timeline = comp_c_detail.get("timeline", [])
    actions = [t["action"] for t in timeline]
    assert "COMPLAINT_ESCALATED" in actions, "Missing COMPLAINT_ESCALATED timeline event"
    print("  [OK] TEST C PASSED: Overdue complaint transitioned to SLA_BREACHED / ESCALATED with timeline logging.")

    # =========================================================================
    # TEST D: Resolved Before Expiry Not Incorrectly Escalated
    # =========================================================================
    print("\n[TEST D] Testing Resolved Complaint is Never Escalated...")
    res_resolve = client.post(f"/api/complaints/{c_a_id}/resolve", json={
        "resolution_notes": "Completed emergency road resurfacing. Road fully open.",
        "officer_name": "Vikram Singh"
    })
    assert res_resolve.status_code == 200
    resolved_detail = res_resolve.json()
    sla_d = resolved_detail.get("sla_metrics") or {}

    print(f"  Status: {resolved_detail.get('status')} | Resolved at: {resolved_detail.get('resolved_at')}")
    print(f"  SLA State: {sla_d.get('sla_state')} | Escalation: {resolved_detail.get('escalation_status')}")
    print(f"  Is Escalated: {sla_d.get('is_escalated')}")

    assert resolved_detail.get("status") == "RESOLVED"
    assert sla_d.get("is_escalated") is False
    assert resolved_detail.get("escalation_status") == "WITHIN_SLA"
    print("  [OK] TEST D PASSED: Resolved complaint is protected from escalation.")

    # =========================================================================
    # TEST E: Re-Analysis Regression (Deadline Anchored to Original created_at)
    # =========================================================================
    print("\n[TEST E] Testing Re-Analysis preserves original created_at & deadline anchor...")
    res_e = client.post("/api/complaints", json={
        "complaint_text": "The street lights near the central bus stand have not been working for the last two weeks. The area becomes very dark at night and people feel unsafe.",
        "location": "Central Bus Stand",
        "category": "Street Lighting"
    })
    assert res_e.status_code == 201
    c_e = res_e.json()
    c_e_id = c_e["id"]
    test_complaint_ids.append(c_e_id)
    if c_e.get("incident_id"):
        touched_incident_ids.add(c_e["incident_id"])

    # Backdate created_at by 10 hours
    original_created = now - timedelta(hours=10)
    expected_deadline = original_created + timedelta(hours=48)
    supabase.table("complaints").update({
        "created_at": original_created.isoformat(),
        "deadline": expected_deadline.isoformat(),
        "status": "SUBMITTED"
    }).eq("id", c_e_id).execute()

    time.sleep(1)

    # Trigger explicit re-analysis
    res_reanalyze = client.post(f"/api/complaints/{c_e_id}/analyze")
    assert res_reanalyze.status_code == 200
    reanalyzed = res_reanalyze.json()

    reanalyzed_created = datetime.fromisoformat(reanalyzed["created_at"].replace("Z", "+00:00"))
    reanalyzed_deadline = datetime.fromisoformat(reanalyzed["deadline"].replace("Z", "+00:00"))

    print(f"  Original created_at:   {original_created.isoformat()}")
    print(f"  Reanalyzed created_at: {reanalyzed['created_at']}")
    print(f"  Reanalyzed deadline:   {reanalyzed['deadline']}")

    diff_created = abs((reanalyzed_created - original_created).total_seconds())
    diff_deadline = abs((reanalyzed_deadline - expected_deadline).total_seconds())

    assert diff_created < 5.0, f"created_at was modified during re-analysis: {reanalyzed['created_at']}"
    assert diff_deadline < 5.0, f"deadline was reset from now instead of original created_at: {reanalyzed['deadline']}"
    print("  [OK] TEST E PASSED: Re-analysis preserved original created_at and anchored deadline.")

    # =========================================================================
    # TEST F: Explicit Officer Escalation (POST /api/complaints/{id}/escalate)
    # =========================================================================
    print("\n[TEST F] Testing POST /api/complaints/{id}/escalate endpoint...")
    res_f_comp = client.post("/api/complaints", json={
        "complaint_text": "Live electric cable dangling near primary school gate.",
        "location": "Sector 9 School",
        "category": "Electricity & Power"
    })
    assert res_f_comp.status_code == 201
    c_f_data = res_f_comp.json()
    c_f_id = c_f_data["id"]
    test_complaint_ids.append(c_f_id)
    if c_f_data.get("incident_id"):
        touched_incident_ids.add(c_f_data["incident_id"])

    res_esc = client.post(f"/api/complaints/{c_f_id}/escalate", json={
        "reason": "Direct electrocution risk to children. Immediate municipal supervisor dispatch required.",
        "officer_name": "Rajesh Kumar"
    })
    assert res_esc.status_code == 200, f"Escalate failed: {res_esc.text}"
    esc_data = res_esc.json()
    assert esc_data["escalation_status"] == "ESCALATED"
    esc_actions = [t["action"] for t in esc_data.get("timeline", [])]
    assert "COMPLAINT_ESCALATED" in esc_actions
    print("  [OK] TEST F PASSED: Explicit officer escalation endpoint functional with timeline entry.")

    print("\n" + "=" * 75)
    print("ALL PHASE 7 SLA & ESCALATION TESTS PASSED WITH 100% SUCCESS!")
    print("=" * 75)

finally:
    teardown()
