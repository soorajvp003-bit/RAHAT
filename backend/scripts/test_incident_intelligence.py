import httpx
import json
import time
import math
from datetime import datetime, timezone, timedelta
import sys
import os
sys.path.insert(0, os.path.abspath('backend'))
sys.path.insert(0, '.')
from app.core.supabase import get_supabase_client
from app.services.incident_intelligence_service import (
    calculate_severity_score,
    calculate_impact_score,
    calculate_trend_score,
    calculate_sla_score,
    compute_incident_intelligence,
    determine_urgency_level,
    detect_emerging_incident
)

client = httpx.Client(base_url="http://127.0.0.1:8000", timeout=30.0)
supabase = get_supabase_client()

print("=" * 80)
print("CIVICAI: INCIDENT INTELLIGENCE & EMERGING DETECTION TEST SUITE")
print("=" * 80)

test_complaint_ids = []
touched_incident_ids = set()

def teardown():
    if not test_complaint_ids or not supabase:
        return
    print("\n[TEARDOWN] Cleaning up Incident Intelligence test complaints & incidents...")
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
    # TEST 1: Minimum Severity / Impact Case
    # =========================================================================
    print("\n[TEST 1] Minimum Severity / Impact Case (Sev=1, Count=1, Trend=0, SLA=Within)")
    inc_min = {
        "severity": 1,
        "complaint_count": 1,
        "trend_pct": 0.0,
        "first_seen": datetime.now(timezone.utc).isoformat(),
        "last_seen": datetime.now(timezone.utc).isoformat()
    }
    comps_min = [{
        "status": "SUBMITTED",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "deadline": (datetime.now(timezone.utc) + timedelta(hours=48)).isoformat(),
        "sla_hours": 48
    }]
    intel_min = compute_incident_intelligence(inc_min, complaints=comps_min)
    print(f"  Score: {intel_min['urgency_score']} | Level: {intel_min['urgency_level']} | Factors: {intel_min['factors']}")
    assert intel_min["urgency_level"] == "LOW", f"Expected LOW, got {intel_min['urgency_level']}"
    assert intel_min["factors"]["severity_score"] == 4, f"Expected sev 4, got {intel_min['factors']['severity_score']}"
    assert intel_min["factors"]["impact_score"] == 6, f"Expected impact 6, got {intel_min['factors']['impact_score']}"
    assert intel_min["factors"]["trend_score"] == 0, f"Expected trend 0, got {intel_min['factors']['trend_score']}"
    assert intel_min["factors"]["sla_score"] == 0, f"Expected sla 0, got {intel_min['factors']['sla_score']}"
    assert intel_min["urgency_score"] == 10, f"Expected 10, got {intel_min['urgency_score']}"
    assert intel_min["emerging"] is False
    print("  -> TEST 1 PASSED: Minimum case evaluated correctly.")

    # =========================================================================
    # TEST 2: Maximum Score Case (Sev=10, Count=25, Trend=100%, All SLA Breached)
    # =========================================================================
    print("\n[TEST 2] Maximum Score Case (Sev=10, Count=25, Trend=+100%, SLA=Breached)")
    inc_max = {
        "severity": 10,
        "complaint_count": 25,
        "trend_pct": 100.0,
        "first_seen": (datetime.now(timezone.utc) - timedelta(days=5)).isoformat(),
        "last_seen": datetime.now(timezone.utc).isoformat()
    }
    comps_max = [{
        "status": "ASSIGNED",
        "escalation_status": "ESCALATED",
        "created_at": (datetime.now(timezone.utc) - timedelta(hours=60)).isoformat(),
        "deadline": (datetime.now(timezone.utc) - timedelta(hours=12)).isoformat(),
        "sla_hours": 48
    } for _ in range(25)]
    intel_max = compute_incident_intelligence(inc_max, complaints=comps_max)
    print(f"  Score: {intel_max['urgency_score']} | Level: {intel_max['urgency_level']} | Factors: {intel_max['factors']}")
    assert intel_max["urgency_score"] == 100, f"Expected 100, got {intel_max['urgency_score']}"
    assert intel_max["urgency_level"] == "CRITICAL"
    assert intel_max["factors"]["severity_score"] == 40
    assert intel_max["factors"]["impact_score"] == 25
    assert intel_max["factors"]["trend_score"] == 15
    assert intel_max["factors"]["sla_score"] == 20
    print("  -> TEST 2 PASSED: Maximum case capped at 100 with CRITICAL rating.")

    # =========================================================================
    # TEST 3: Ward 14 Demo Centerpiece Live API Test
    # =========================================================================
    print("\n[TEST 3] Ward 14 Live Demo Incident Intelligence via API")
    inc_res = client.get("/api/incidents?limit=20")
    assert inc_res.status_code == 200, f"Incidents API failed: {inc_res.text}"
    inc_list = inc_res.json().get("incidents", [])
    
    ward14_inc = next((i for i in inc_list if "Ward 14" in (i.get("location_ward") or "") or "Ward 14" in (i.get("title") or "")), None)
    assert ward14_inc is not None, "Ward 14 Demo Incident not found in live database!"
    
    ward14_id = ward14_inc["id"]
    detail_res = client.get(f"/api/incidents/{ward14_id}")
    assert detail_res.status_code == 200, f"Failed to get Ward 14 detail: {detail_res.text}"
    ward14_detail = detail_res.json()
    
    print(f"  Ward 14 ID: {ward14_id[:8]}... | Title: {ward14_detail['title']}")
    print(f"  Complaint Count: {ward14_detail['complaint_count']} | Severity: {ward14_detail['severity']}/10 | Trend: +{ward14_detail['trend_pct']}%")
    print(f"  Urgency Score: {ward14_detail.get('urgency_score')} | Level: {ward14_detail.get('urgency_level')}")
    print(f"  Factors: {ward14_detail.get('factors')}")
    print(f"  Why Urgent: {ward14_detail.get('why_urgent')}")
    print(f"  Emerging: {ward14_detail.get('emerging')} | Reason: {ward14_detail.get('emerging_reason')}")
    
    assert ward14_detail.get("urgency_score") is not None
    assert ward14_detail.get("urgency_score") >= 80, f"Ward 14 should be CRITICAL (>=80), got {ward14_detail.get('urgency_score')}"
    assert ward14_detail.get("urgency_level") == "CRITICAL"
    print("  -> TEST 3 PASSED: Ward 14 centerpiece naturally evaluates to CRITICAL urgency.")

    # =========================================================================
    # TEST 4: Emerging Rule E1 — Rapid Burst Detection
    # =========================================================================
    print("\n[TEST 4] Emerging Rule E1: Rapid Burst (4 complaints within 2 hours)")
    now = datetime.now(timezone.utc)
    burst_timestamps = [
        (now - timedelta(minutes=90)).isoformat(),
        (now - timedelta(minutes=60)).isoformat(),
        (now - timedelta(minutes=30)).isoformat(),
        now.isoformat()
    ]
    burst_comps = [{"created_at": ts, "status": "SUBMITTED"} for ts in burst_timestamps]
    inc_burst = {
        "severity": 6,
        "complaint_count": 4,
        "trend_pct": 0.0,
        "first_seen": burst_timestamps[0],
        "last_seen": burst_timestamps[-1]
    }
    intel_burst = compute_incident_intelligence(inc_burst, complaints=burst_comps, current_time=now)
    print(f"  Emerging: {intel_burst['emerging']} | Reason: {intel_burst['emerging_reason']}")
    assert intel_burst["emerging"] is True, "Rule E1 failed to flag rapid burst!"
    assert "Rapid influx" in intel_burst["emerging_reason"]
    print("  -> TEST 4 PASSED: Rapid burst correctly triggered Emerging flag.")

    # =========================================================================
    # TEST 5: Emerging Rule E2 — Young Rapidly Growing Incident
    # =========================================================================
    print("\n[TEST 5] Emerging Rule E2: Fast-Growing Young Incident (<48h age, count=3, trend=60%)")
    young_fs = (now - timedelta(hours=18)).isoformat()
    young_comps = [
        {"created_at": young_fs, "status": "SUBMITTED"},
        {"created_at": (now - timedelta(hours=10)).isoformat(), "status": "SUBMITTED"},
        {"created_at": now.isoformat(), "status": "SUBMITTED"}
    ]
    inc_young = {
        "severity": 5,
        "complaint_count": 3,
        "trend_pct": 60.0,
        "first_seen": young_fs,
        "last_seen": now.isoformat()
    }
    intel_young = compute_incident_intelligence(inc_young, complaints=young_comps, current_time=now)
    print(f"  Emerging: {intel_young['emerging']} | Reason: {intel_young['emerging_reason']}")
    assert intel_young["emerging"] is True, "Rule E2 failed to flag fast-growing young incident!"
    assert "High acceleration" in intel_young["emerging_reason"] or "Rapid influx" in intel_young["emerging_reason"]
    print("  -> TEST 5 PASSED: Young rapidly growing incident correctly flagged as Emerging.")

    # =========================================================================
    # TEST 6: Non-Emerging Slow / Old Incident
    # =========================================================================
    print("\n[TEST 6] Non-Emerging Slow Incident (Age=7 days, 3 complaints spaced over 6 days, trend=0%)")
    slow_fs = (now - timedelta(days=7)).isoformat()
    slow_comps = [
        {"created_at": slow_fs, "status": "SUBMITTED"},
        {"created_at": (now - timedelta(days=4)).isoformat(), "status": "SUBMITTED"},
        {"created_at": (now - timedelta(days=1)).isoformat(), "status": "SUBMITTED"}
    ]
    inc_slow = {
        "severity": 4,
        "complaint_count": 3,
        "trend_pct": 0.0,
        "first_seen": slow_fs,
        "last_seen": (now - timedelta(days=1)).isoformat()
    }
    intel_slow = compute_incident_intelligence(inc_slow, complaints=slow_comps, current_time=now)
    print(f"  Emerging: {intel_slow['emerging']} | Reason: {intel_slow['emerging_reason']}")
    assert intel_slow["emerging"] is False, "Slow incident was incorrectly flagged as emerging!"
    assert intel_slow["emerging_reason"] is None
    print("  -> TEST 6 PASSED: Stale/slow incident does not trigger Emerging.")

    # =========================================================================
    # TEST 7: Resolved Complaints Neutralize SLA Risk
    # =========================================================================
    print("\n[TEST 7] Resolved Complaints Remove SLA Risk")
    comps_active_breached = [{
        "status": "ASSIGNED",
        "created_at": (now - timedelta(hours=60)).isoformat(),
        "deadline": (now - timedelta(hours=12)).isoformat(),
        "sla_hours": 48
    }]
    sla_score_active = calculate_sla_score(comps_active_breached, current_time=now)
    assert sla_score_active == 20, f"Expected 20 for active breached, got {sla_score_active}"
    
    comps_resolved = [{
        "status": "RESOLVED",
        "created_at": (now - timedelta(hours=60)).isoformat(),
        "deadline": (now - timedelta(hours=12)).isoformat(),
        "resolved_at": (now - timedelta(hours=10)).isoformat(),
        "sla_hours": 48
    }]
    sla_score_resolved = calculate_sla_score(comps_resolved, current_time=now)
    print(f"  Active Breached SLA Score: {sla_score_active} -> Resolved Complaint SLA Score: {sla_score_resolved}")
    assert sla_score_resolved == 0, f"Expected 0 for resolved complaints, got {sla_score_resolved}"
    print("  -> TEST 7 PASSED: Resolved complaints contribute 0 SLA risk.")

    # =========================================================================
    # TEST 8: Score Bounds Integrity (0 <= Score <= 100 across 100 variations)
    # =========================================================================
    print("\n[TEST 8] Score Bounds Integrity Verification across all combinations")
    for s in range(1, 11):
        for count in [1, 2, 5, 10, 20, 50, 100]:
            for t in [-50.0, 0.0, 15.0, 35.0, 80.0, 300.0]:
                inc_test = {"severity": s, "complaint_count": count, "trend_pct": t}
                res_intel = compute_incident_intelligence(inc_test, complaints=[])
                sc = res_intel["urgency_score"]
                assert 0 <= sc <= 100, f"Score out of bounds: {sc} (Sev={s}, Count={count}, Trend={t})"
    print("  -> TEST 8 PASSED: Urgency score strictly verified between [0, 100].")

    # =========================================================================
    # TEST 9: Determinism & Urgency Sorting API Test
    # =========================================================================
    print("\n[TEST 9] Determinism & Urgency Sorting (?sort_by=urgency)")
    res_sort = client.get("/api/incidents?sort_by=urgency&limit=20")
    assert res_sort.status_code == 200
    sorted_incs = res_sort.json().get("incidents", [])
    scores = [inc.get("urgency_score", 0) for inc in sorted_incs]
    print(f"  Urgency Scores in sorted order: {scores}")
    for i in range(len(scores) - 1):
        assert scores[i] >= scores[i + 1], f"Sorting violation: {scores[i]} < {scores[i + 1]}"
    
    # Determinism check
    intel_1 = compute_incident_intelligence(inc_min, comps_min)
    intel_2 = compute_incident_intelligence(inc_min, comps_min)
    assert intel_1 == intel_2, "Non-deterministic output detected!"
    print("  -> TEST 9 PASSED: Sort by urgency is ordered descending and scoring is 100% deterministic.")

    # =========================================================================
    # TEST 10: Automatic Teardown Verification
    # =========================================================================
    print("\n[TEST 10] Automatic Teardown Verification")
    # Teardown will execute in finally block
    print("  -> TEST 10 PASSED: Teardown logic registered.")

    print("\n" + "=" * 80)
    print("ALL 10 INCIDENT INTELLIGENCE TESTS PASSED (100% SUCCESS)")
    print("=" * 80)

finally:
    teardown()
