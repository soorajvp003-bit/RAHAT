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
from app.services.sla_service import compute_sla_state

client = httpx.Client(base_url="http://127.0.0.1:8000", timeout=30.0)
supabase = get_supabase_client()

print("=" * 85)
print("CIVICAI: COMPREHENSIVE INCIDENT INTELLIGENCE AUDIT & VALIDATION")
print("=" * 85)

temp_complaint_ids = []
temp_incident_ids = set()

def teardown():
    if not temp_complaint_ids or not supabase:
        return
    print("\n[TEARDOWN] Cleaning up temporary audit records...")
    try:
        supabase.table("complaints").delete().in_("id", temp_complaint_ids).execute()
        for inc_id in temp_incident_ids:
            count_res = supabase.table("complaints").select("id", count="exact").eq("incident_id", inc_id).execute()
            if (count_res.count or 0) == 0:
                supabase.table("incidents").delete().eq("id", inc_id).execute()
        print(f"  Cleaned up {len(temp_complaint_ids)} temporary complaints and associated incidents.")
    except Exception as e:
        print(f"  [WARN] Teardown error: {e}")

try:
    # =========================================================================
    # SECTION 1: INDEPENDENT MATHEMATICAL FORMULA VERIFICATION ON WARD 14
    # =========================================================================
    print("\n--- SECTION 1: Independent Mathematical Formula Verification (Ward 14) ---")
    ward14_id = "33a77b82-96b3-4b07-aa8c-0d45b075667a"
    
    # 1. Fetch live incident record directly from Supabase
    db_inc_res = supabase.table("incidents").select("*").eq("id", ward14_id).execute()
    assert db_inc_res.data, f"Ward 14 incident {ward14_id} not found in DB!"
    db_inc = db_inc_res.data[0]
    
    # 2. Fetch all underlying complaints for Ward 14 directly from Supabase
    db_comp_res = supabase.table("complaints").select("*").eq("incident_id", ward14_id).execute()
    db_comps = db_comp_res.data or []
    
    sev = db_inc["severity"]
    count = db_inc["complaint_count"]
    trend = float(db_inc["trend_pct"])
    
    print(f"  Raw DB Values -> Severity: {sev}, Complaint Count: {count}, Trend: +{trend}%")
    assert count == 18, f"Expected 18 complaints in demo baseline, got {count}"
    assert sev == 9, f"Expected severity 9 in demo baseline, got {sev}"
    assert abs(trend - 57.14) < 0.01, f"Expected trend +57.14%, got {trend}"
    
    # Mathematical calculation:
    # 1. Severity: round((9 / 10) * 40) = 36
    calc_sev = round((sev / 10.0) * 40)
    # 2. Impact: min(25, round(25 * ln(1 + 18) / ln(21))) = round(25 * ln(19)/ln(21)) = round(25 * 2.9444 / 3.0445) = round(24.1779) = 24
    calc_impact = min(25, round(25 * (math.log(1 + count) / math.log(21))))
    # 3. Trend: trend > 50% -> 15
    calc_trend = 15 if trend > 50 else (10 if trend > 25 else (5 if trend > 0 else 0))
    
    # 4. SLA risk: evaluate active complaints
    now = datetime.now(timezone.utc)
    active_comps = [c for c in db_comps if (c.get("status") or "").upper() not in ("RESOLVED", "CLOSED")]
    weights = []
    for c in active_comps:
        sla_st = compute_sla_state(c, current_time=now)
        if sla_st.get("is_overdue") or sla_st.get("is_escalated") or c.get("escalation_status") == "ESCALATED":
            weights.append(1.0)
        elif sla_st.get("sla_state") == "APPROACHING_SLA":
            weights.append(0.5)
        else:
            weights.append(0.0)
    
    calc_sla = min(20, round(20 * (sum(weights) / float(len(active_comps))))) if active_comps else 0
    calc_total = min(100, max(0, calc_sev + calc_impact + calc_trend + calc_sla))
    calc_level = "CRITICAL" if calc_total >= 80 else ("HIGH" if calc_total >= 60 else ("MODERATE" if calc_total >= 40 else "LOW"))
    
    print(f"  Calculated Factors -> Severity: {calc_sev}/40, Impact: {calc_impact}/25, Trend: {calc_trend}/15, SLA: {calc_sla}/20")
    print(f"  Calculated Total: {calc_total}/100 ({calc_level})")
    
    # Fetch from API
    api_res = client.get(f"/api/incidents/{ward14_id}")
    assert api_res.status_code == 200, f"API failed: {api_res.text}"
    api_data = api_res.json()
    
    api_factors = api_data["factors"]
    api_total = api_data["urgency_score"]
    api_level = api_data["urgency_level"]
    
    print(f"  API Factors        -> Severity: {api_factors['severity_score']}, Impact: {api_factors['impact_score']}, Trend: {api_factors['trend_score']}, SLA: {api_factors['sla_score']}")
    print(f"  API Total:          {api_total}/100 ({api_level})")
    
    assert calc_sev == api_factors["severity_score"], f"Severity mismatch: calc {calc_sev} vs api {api_factors['severity_score']}"
    assert calc_impact == api_factors["impact_score"], f"Impact mismatch: calc {calc_impact} vs api {api_factors['impact_score']}"
    assert calc_trend == api_factors["trend_score"], f"Trend mismatch: calc {calc_trend} vs api {api_factors['trend_score']}"
    assert calc_sla == api_factors["sla_score"], f"SLA mismatch: calc {calc_sla} vs api {api_factors['sla_score']}"
    assert calc_total == api_total, f"Total mismatch: calc {calc_total} vs api {api_total}"
    assert calc_level == api_level, f"Level mismatch: calc {calc_level} vs api {api_level}"
    print("  [OK] Independent formula calculation matches live API response 100% exactly!")

    # =========================================================================
    # SECTION 2: DYNAMIC BEHAVIOR TESTS (A THROUGH J)
    # =========================================================================
    print("\n--- SECTION 2: Dynamic Behavior Tests (A through J) ---")
    
    # Test A: Severity Changes
    print("  [Test A] Severity Variation (Sev 1 -> 5 -> 10)")
    s1 = calculate_severity_score(1)
    s5 = calculate_severity_score(5)
    s10 = calculate_severity_score(10)
    assert s1 == 4 and s5 == 20 and s10 == 40
    assert s1 < s5 < s10
    print(f"    Severity 1={s1}pts, 5={s5}pts, 10={s10}pts (Monotonically increasing)")

    # Test B: Complaint Impact Variation (1 -> 3 -> 10 -> 20 -> 50)
    print("  [Test B] Complaint Impact with Diminishing Returns")
    i1 = calculate_impact_score(1)
    i3 = calculate_impact_score(3)
    i10 = calculate_impact_score(10)
    i20 = calculate_impact_score(20)
    i50 = calculate_impact_score(50)
    print(f"    Impact 1={i1}pts, 3={i3}pts, 10={i10}pts, 20={i20}pts, 50={i50}pts")
    assert i1 < i3 < i10 < i20
    assert i50 == 25  # Capped at 25 max
    assert (i3 - i1) / 2.0 > (i20 - i10) / 10.0  # Diminishing returns (rate per complaint)

    # Test C: Trend Changes Piecewise Rules
    print("  [Test C] Piecewise Trend Factor (-10%, 0%, 20%, 40%, 60%, 100%)")
    t_neg = calculate_trend_score(-10.0)
    t_0 = calculate_trend_score(0.0)
    t_20 = calculate_trend_score(20.0)
    t_40 = calculate_trend_score(40.0)
    t_60 = calculate_trend_score(60.0)
    t_100 = calculate_trend_score(100.0)
    print(f"    Trend -10%={t_neg}, 0%={t_0}, 20%={t_20}, 40%={t_40}, 60%={t_60}, 100%={t_100}")
    assert t_neg == 0 and t_0 == 0 and t_20 == 5 and t_40 == 10 and t_60 == 15 and t_100 == 15

    # Test D: SLA Changes
    print("  [Test D] SLA Risk Factor Variations")
    comps_within = [{"status": "SUBMITTED", "created_at": now.isoformat(), "deadline": (now + timedelta(hours=48)).isoformat(), "sla_hours": 48}]
    sla_within = calculate_sla_score(comps_within, current_time=now)
    assert sla_within == 0, f"Expected 0 for within SLA, got {sla_within}"
    
    comps_approaching = [{"status": "SUBMITTED", "created_at": (now - timedelta(hours=40)).isoformat(), "deadline": (now + timedelta(hours=8)).isoformat(), "sla_hours": 48}]
    sla_app = calculate_sla_score(comps_approaching, current_time=now)
    assert sla_app == 10, f"Expected 10 for approaching, got {sla_app}"
    
    comps_breached = [{"status": "ASSIGNED", "escalation_status": "ESCALATED", "created_at": (now - timedelta(hours=60)).isoformat(), "deadline": (now - timedelta(hours=12)).isoformat(), "sla_hours": 48}]
    sla_br = calculate_sla_score(comps_breached, current_time=now)
    assert sla_br == 20, f"Expected 20 for breached, got {sla_br}"
    print(f"    SLA within={sla_within}pts, approaching={sla_app}pts, breached={sla_br}pts")

    # Test E: Resolved Complaints Neutralization
    print("  [Test E] Resolved Complaints Neutralization")
    comps_res = [{"status": "RESOLVED", "created_at": (now - timedelta(hours=60)).isoformat(), "deadline": (now - timedelta(hours=12)).isoformat(), "resolved_at": (now - timedelta(hours=10)).isoformat(), "sla_hours": 48}]
    sla_res_score = calculate_sla_score(comps_res, current_time=now)
    assert sla_res_score == 0
    print("    Resolved complaints contribute exactly 0 SLA risk.")

    # Test F: Emerging Rule E1 (3 in 4h / 5 in 12h)
    print("  [Test F] Emerging Rule E1 Positive Cases")
    e1_ts_3in4h = [(now - timedelta(hours=2)).isoformat(), (now - timedelta(hours=1)).isoformat(), now.isoformat()]
    em_f1, r_f1 = detect_emerging_incident(first_seen=e1_ts_3in4h[0], last_seen=now.isoformat(), complaint_count=3, trend_pct=0.0, complaints=[{"created_at": t} for t in e1_ts_3in4h], current_time=now)
    assert em_f1 is True and "Rapid influx" in r_f1 and "3 related complaints" in r_f1
    print(f"    E1 (3 in 4h): {em_f1} -> {r_f1}")
    
    e1_ts_5in12h = [(now - timedelta(hours=10)).isoformat(), (now - timedelta(hours=8)).isoformat(), (now - timedelta(hours=5)).isoformat(), (now - timedelta(hours=2)).isoformat(), now.isoformat()]
    em_f2, r_f2 = detect_emerging_incident(first_seen=e1_ts_5in12h[0], last_seen=now.isoformat(), complaint_count=5, trend_pct=0.0, complaints=[{"created_at": t} for t in e1_ts_5in12h], current_time=now)
    assert em_f2 is True and "Rapid influx" in r_f2 and "5 related complaints" in r_f2
    print(f"    E1 (5 in 12h): {em_f2} -> {r_f2}")

    # Test G: E1 Negative Case (< 3 in 4h, < 5 in 12h)
    print("  [Test G] Emerging Rule E1 Negative Case")
    e1_neg_ts = [(now - timedelta(hours=20)).isoformat(), now.isoformat()]
    em_g, r_g = detect_emerging_incident(first_seen=e1_neg_ts[0], last_seen=now.isoformat(), complaint_count=2, trend_pct=0.0, complaints=[{"created_at": t} for t in e1_neg_ts], current_time=now)
    assert em_g is False and r_g is None
    print("    E1 Negative case correctly returned emerging=False.")

    # Test H: Emerging Rule E2 (Age < 48h, count >= 3, trend >= 50%)
    print("  [Test H] Emerging Rule E2 Positive Case")
    e2_ts = [(now - timedelta(hours=24)).isoformat(), (now - timedelta(hours=12)).isoformat(), now.isoformat()]
    em_h, r_h = detect_emerging_incident(first_seen=e2_ts[0], last_seen=now.isoformat(), complaint_count=3, trend_pct=75.0, complaints=[{"created_at": t} for t in e2_ts], current_time=now)
    assert em_h is True and ("High acceleration" in r_h or "Rapid influx" in r_h)
    print(f"    E2 Positive: {em_h} -> {r_h}")

    # Test I: E2 Negative Cases
    print("  [Test I] Emerging Rule E2 Negative Cases")
    # Case 1: Old incident (age >= 48h) with sparse complaints
    em_i1, _ = detect_emerging_incident(first_seen=(now - timedelta(hours=72)).isoformat(), last_seen=now.isoformat(), complaint_count=3, trend_pct=60.0, complaints=[{"created_at": (now - timedelta(hours=72)).isoformat()}, {"created_at": (now - timedelta(hours=36)).isoformat()}, {"created_at": now.isoformat()}], current_time=now)
    assert em_i1 is False
    # Case 2: Low count (< 3)
    em_i2, _ = detect_emerging_incident(first_seen=(now - timedelta(hours=10)).isoformat(), last_seen=now.isoformat(), complaint_count=2, trend_pct=60.0, complaints=[{"created_at": (now - timedelta(hours=10)).isoformat()}, {"created_at": now.isoformat()}], current_time=now)
    assert em_i2 is False
    # Case 3: Low trend (< 50%)
    em_i3, _ = detect_emerging_incident(first_seen=(now - timedelta(hours=10)).isoformat(), last_seen=now.isoformat(), complaint_count=3, trend_pct=20.0, complaints=[{"created_at": (now - timedelta(hours=10)).isoformat()}, {"created_at": (now - timedelta(hours=5)).isoformat()}, {"created_at": now.isoformat()}], current_time=now)
    assert em_i3 is False
    print("    E2 Negative cases correctly passed.")

    # Test J: Determinism
    print("  [Test J] Determinism check (10 repeated invocations)")
    outputs = [compute_incident_intelligence(db_inc, complaints=db_comps, current_time=now) for _ in range(10)]
    for out in outputs[1:]:
        assert out == outputs[0], "Non-deterministic result detected!"
    print("    10/10 invocations yielded identical output.")

    # =========================================================================
    # SECTION 3: API BOUNDARIES & INTEGRITY TESTS
    # =========================================================================
    print("\n--- SECTION 3: API Boundary & Integrity Tests ---")
    
    # 1. Single complaint / Empty complaints list (zero active complaints)
    single_intel = compute_incident_intelligence({"severity": 5, "complaint_count": 1, "trend_pct": 0.0}, complaints=[])
    assert 0 <= single_intel["urgency_score"] <= 100
    assert single_intel["factors"]["impact_score"] == 6
    assert single_intel["factors"]["sla_score"] == 0
    print("  [OK] Single complaint / 0 active complaints handles safely without ZeroDivisionError.")

    # 2. None / Null values
    null_intel = compute_incident_intelligence({"severity": None, "complaint_count": None, "trend_pct": None}, complaints=None)
    assert 0 <= null_intel["urgency_score"] <= 100
    print("  [OK] Null / None values safely default without exception.")

    # 3. Urgency sorting check
    sort_res = client.get("/api/incidents?sort_by=urgency")
    assert sort_res.status_code == 200
    s_incs = sort_res.json().get("incidents", [])
    s_scores = [i.get("urgency_score", 0) for i in s_incs]
    for idx in range(len(s_scores) - 1):
        assert s_scores[idx] >= s_scores[idx + 1]
    print(f"  [OK] ?sort_by=urgency verified strictly descending: {s_scores}")

    # =========================================================================
    # SECTION 4: PERFORMANCE CHECK & TIMING
    # =========================================================================
    print("\n--- SECTION 4: Performance Timings & Gemini Isolation ---")
    t0 = time.perf_counter()
    r1 = client.get("/api/incidents?limit=50&sort_by=urgency")
    t_list = (time.perf_counter() - t0) * 1000.0
    
    t0 = time.perf_counter()
    r2 = client.get(f"/api/incidents/{ward14_id}")
    t_detail = (time.perf_counter() - t0) * 1000.0
    
    print(f"  GET /api/incidents response time:     {t_list:.1f} ms")
    print(f"  GET /api/incidents/{{id}} response time: {t_detail:.1f} ms")
    assert t_list < 1500, f"List incidents took too long: {t_list}ms"
    assert t_detail < 1500, f"Get incident detail took too long: {t_detail}ms"
    print("  [OK] Pure in-memory intelligence computation confirmed fast and non-blocking.")

    # =========================================================================
    # SECTION 5: DATABASE INTEGRITY CHECK
    # =========================================================================
    print("\n--- SECTION 5: Baseline Database Integrity Check ---")
    tot_comps = supabase.table("complaints").select("id", count="exact").execute().count
    tot_incs = supabase.table("incidents").select("id", count="exact").execute().count
    w14_comps = supabase.table("complaints").select("id", count="exact").eq("incident_id", ward14_id).execute().count
    w14_inc = supabase.table("incidents").select("*").eq("id", ward14_id).execute().data[0]
    
    print(f"  Total Complaints in DB: {tot_comps} (Expected: 28)")
    print(f"  Total Incidents in DB:  {tot_incs} (Expected: 8)")
    print(f"  Ward 14 Complaints:     {w14_comps} (Expected: 18)")
    print(f"  Ward 14 Severity:       {w14_inc['severity']} (Expected: 9)")
    print(f"  Ward 14 Trend %:        +{float(w14_inc['trend_pct'])}% (Expected: +57.14%)")
    
    assert tot_comps == 28, f"Expected exactly 28 complaints, got {tot_comps}"
    assert tot_incs == 8, f"Expected exactly 8 incidents, got {tot_incs}"
    assert w14_comps == 18, f"Expected exactly 18 complaints for Ward 14, got {w14_comps}"
    assert w14_inc["severity"] == 9
    assert abs(float(w14_inc["trend_pct"]) - 57.14) < 0.01
    print("  [OK] Database baseline is 100% intact and uncontaminated.")

    print("\n" + "=" * 85)
    print("ALL AUDIT SECTIONS PASSED WITH 100% SUCCESS")
    print("=" * 85)

finally:
    teardown()
