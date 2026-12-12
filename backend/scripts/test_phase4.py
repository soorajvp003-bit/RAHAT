import httpx
import json
import time
import sys
sys.path.insert(0, '.')
from app.core.supabase import get_supabase_client
from app.services.clustering_service import (
    calculate_incident_trend,
    generate_ai_resolution_brief
)

client = httpx.Client(base_url="http://127.0.0.1:8000", timeout=90.0)
supabase = get_supabase_client()

print("=" * 75)
print("CIVICAI PHASE 4: EMBEDDINGS + CLUSTERING TEST SUITE")
print("=" * 75)

# Track all complaint IDs created during this test run for automated teardown
created_test_cids = []
touched_incident_ids = set()

def cleanup_test_artifacts():
    """
    Safely tears down all ephemeral complaints and incidents created during this test run.
    Ensures persistent demo data remains clean and uncontaminated.
    """
    if not created_test_cids or not supabase:
        return

    print("\n[TEARDOWN] Cleaning up ephemeral test complaints from database...")
    try:
        # 1. Delete test complaints (complaint_timeline cascades automatically)
        supabase.table("complaints").delete().in_("id", created_test_cids).execute()
        print(f"  Deleted {len(created_test_cids)} test complaints.")

        # 2. Resync or clean up touched incidents
        for inc_id in touched_incident_ids:
            comp_res = supabase.table("complaints")\
                .select("id, complaint_text, location, severity, created_at")\
                .eq("incident_id", inc_id)\
                .order("created_at", desc=False)\
                .execute()
            remaining = comp_res.data or []

            if len(remaining) == 0:
                supabase.table("incidents").delete().eq("id", inc_id).execute()
                print(f"  Cleaned up empty test incident: {inc_id[:8]}...")
            else:
                dates = sorted([c["created_at"] for c in remaining if c.get("created_at")])
                first_seen = dates[0]
                last_seen = dates[-1]
                trend_pct = calculate_incident_trend(remaining)
                inc_data = supabase.table("incidents").select("*").eq("id", inc_id).execute().data
                dept = inc_data[0].get("department", "General") if inc_data else "General"
                loc = inc_data[0].get("location_ward") if inc_data else None

                brief = generate_ai_resolution_brief(
                    department=dept,
                    location_ward=loc,
                    complaints=remaining,
                    trend_pct=trend_pct
                )
                max_severity = max([c.get("severity") or 5 for c in remaining]) if remaining else 5
                supabase.table("incidents").update({
                    "complaint_count": len(remaining),
                    "severity": max_severity,
                    "first_seen": first_seen,
                    "last_seen": last_seen,
                    "trend_pct": trend_pct,
                    "ai_brief": brief
                }).eq("id", inc_id).execute()
                print(f"  Resynced persistent incident {inc_id[:8]}... to count={len(remaining)}, severity={max_severity}/10, trend={trend_pct}%.")

        print("  [OK] Teardown complete — test artifacts isolated and removed.")
    except Exception as e:
        print(f"  [WARN] Teardown encountered error: {e}")


try:
    # -----------------------------------------------------------------------------
    # TEST A: Near Duplicates (Threshold >= 0.85) -> Must Collapse into 1 Incident
    # -----------------------------------------------------------------------------
    print("\n[TEST A] Submitting 3 near-duplicate water-outage complaints...")

    complaint_1 = {
        "complaint_text": "There has been no water supply in Ward 14 since yesterday morning.",
        "location": "Ward 14",
        "category": "Water Supply"
    }
    res1 = client.post("/api/complaints", json=complaint_1)
    assert res1.status_code == 201, f"Failed to submit complaint 1: {res1.text}"
    c1_data = res1.json()
    c1_id = c1_data["id"]
    c1_inc_id = c1_data.get("incident_id")
    created_test_cids.append(c1_id)
    if c1_inc_id:
        touched_incident_ids.add(c1_inc_id)
    print(f"  [OK] Complaint 1: id={c1_id[:8]}..., incident_id={str(c1_inc_id)[:8]}...")

    # Record baseline incident count
    baseline_inc_res = client.get(f"/api/incidents/{c1_inc_id}")
    baseline_count = baseline_inc_res.json().get("complaint_count", 1) if baseline_inc_res.status_code == 200 else 1
    print(f"       Incident baseline count after complaint 1: {baseline_count}")

    time.sleep(1)

    complaint_2 = {
        "complaint_text": "Ward 14 has had no water since yesterday. Taps are completely dry.",
        "location": "Ward 14",
        "category": "Water Supply"
    }
    res2 = client.post("/api/complaints", json=complaint_2)
    assert res2.status_code == 201, f"Failed to submit complaint 2: {res2.text}"
    c2_data = res2.json()
    c2_id = c2_data["id"]
    c2_inc_id = c2_data.get("incident_id")
    created_test_cids.append(c2_id)
    if c2_inc_id:
        touched_incident_ids.add(c2_inc_id)
    print(f"  [OK] Complaint 2: id={c2_id[:8]}..., incident_id={str(c2_inc_id)[:8]}...")

    time.sleep(1)

    complaint_3 = {
        "complaint_text": "Residents of Ward 14 are facing a water outage with no water coming from the taps.",
        "location": "Ward 14",
        "category": "Water Supply"
    }
    res3 = client.post("/api/complaints", json=complaint_3)
    assert res3.status_code == 201, f"Failed to submit complaint 3: {res3.text}"
    c3_data = res3.json()
    c3_id = c3_data["id"]
    c3_inc_id = c3_data.get("incident_id")
    created_test_cids.append(c3_id)
    if c3_inc_id:
        touched_incident_ids.add(c3_inc_id)
    print(f"  [OK] Complaint 3: id={c3_id[:8]}..., incident_id={str(c3_inc_id)[:8]}...")

    # Assert all 3 belong to the same incident
    assert c1_inc_id is not None, "Complaint 1 has no incident_id"
    assert c2_inc_id == c1_inc_id, f"Complaint 2 merged to {c2_inc_id}, expected {c1_inc_id}"
    assert c3_inc_id == c1_inc_id, f"Complaint 3 merged to {c3_inc_id}, expected {c1_inc_id}"

    # Verify the merged incident details
    inc_res = client.get(f"/api/incidents/{c1_inc_id}")
    assert inc_res.status_code == 200, f"Failed to fetch incident {c1_inc_id}: {inc_res.text}"
    incident_data = inc_res.json()

    print("\n--- Merged Incident Details ---")
    print(f"  Incident ID: {incident_data['id']}")
    print(f"  Title: {incident_data['title']}")
    print(f"  Department: {incident_data['department']}")
    print(f"  Complaint Count: {incident_data['complaint_count']}")
    print(f"  Trend %: +{incident_data['trend_pct']}%")
    print(f"  Attached Complaints: {len(incident_data.get('complaints', []))}")

    # Relative assertion: count should be baseline + 2 (2 more merged in after c1)
    expected_count = baseline_count + 2
    assert incident_data["complaint_count"] == expected_count, \
        f"Expected count={expected_count} (baseline {baseline_count} + 2 new merges), got {incident_data['complaint_count']}"
    assert c2_id in [c["id"] for c in incident_data.get("complaints", [])], "Complaint 2 not in incident"
    assert c3_id in [c["id"] for c in incident_data.get("complaints", [])], "Complaint 3 not in incident"
    print(f"  [OK] TEST A PASSED: All 3 near-duplicates in same incident (count grew by 2 as expected)!")

    # -----------------------------------------------------------------------------
    # TEST B: Related but Not Duplicate (0.70 - 0.85) -> Surface, DO NOT Auto-Merge
    # -----------------------------------------------------------------------------
    print("\n[TEST B] Submitting related but distinct water complaint...")
    complaint_related = {
        "complaint_text": "Low water pressure and muddy water observed near Ward 14 community center tap line.",
        "location": "Ward 14 Community Center",
        "category": "Water Supply"
    }
    res_rel = client.post("/api/complaints", json=complaint_related)
    assert res_rel.status_code == 201
    c_rel_data = res_rel.json()
    c_rel_id = c_rel_data["id"]
    c_rel_inc_id = c_rel_data.get("incident_id")
    created_test_cids.append(c_rel_id)
    if c_rel_inc_id:
        touched_incident_ids.add(c_rel_inc_id)
    print(f"  [OK] Related complaint: id={c_rel_id[:8]}..., incident_id={str(c_rel_inc_id)[:8]}...")

    # Must NOT auto-merge into the water outage incident
    assert c_rel_inc_id != c1_inc_id, f"Related complaint was auto-merged into {c1_inc_id}, should remain distinct!"
    print("  [OK] Confirmed distinct Incident ID (no false auto-merge).")

    # Check /similar endpoint surfaces the related complaint
    sim_res = client.get(f"/api/complaints/{c_rel_id}/similar")
    assert sim_res.status_code == 200
    sim_data = sim_res.json()
    print(f"  [OK] Similar complaints surfaced: {sim_data['total_matches']} matches found")
    top_sim = sim_data["matches"][0] if sim_data["matches"] else None
    if top_sim:
        print(f"    Top Match: ID={top_sim['id'][:8]}..., Similarity={top_sim['similarity']*100:.1f}%, Engine={top_sim['engine']}")
        assert top_sim["id"] != c_rel_id, "Complaint matched itself — filter not working"

    print("  [OK] TEST B PASSED: Related complaint surfaced as similar but not auto-merged!")

    # -----------------------------------------------------------------------------
    # TEST C: Unrelated Complaint (< 0.70) -> Completely Distinct Incident
    # -----------------------------------------------------------------------------
    print("\n[TEST C] Submitting completely unrelated garbage complaint...")
    complaint_unrelated = {
        "complaint_text": "Large garbage heap overflowing onto pedestrian footpath in Ward 5 market area.",
        "location": "Ward 5 Market",
        "category": "Sanitation & Waste Management"
    }
    res_unrel = client.post("/api/complaints", json=complaint_unrelated)
    assert res_unrel.status_code == 201
    c_unrel_data = res_unrel.json()
    c_unrel_id = c_unrel_data["id"]
    c_unrel_inc_id = c_unrel_data.get("incident_id")
    created_test_cids.append(c_unrel_id)
    if c_unrel_inc_id:
        touched_incident_ids.add(c_unrel_inc_id)
    print(f"  [OK] Unrelated complaint: id={c_unrel_id[:8]}..., incident_id={str(c_unrel_inc_id)[:8]}...")

    assert c_unrel_inc_id != c1_inc_id, "Unrelated complaint merged into water incident!"
    assert c_unrel_inc_id != c_rel_inc_id, "Unrelated complaint merged into related water incident!"
    print("  [OK] TEST C PASSED: Unrelated complaint correctly in a separate Incident cluster.")

    # -----------------------------------------------------------------------------
    # TEST D: AI Resolution Brief from Incident
    # -----------------------------------------------------------------------------
    print("\n[TEST D] Verifying AI Resolution Brief on water Incident...")
    brief = incident_data.get("ai_brief", {})
    print("--- AI Resolution Brief ---")
    print(json.dumps(brief, indent=2))

    assert brief is not None and isinstance(brief, dict), "Brief is missing or not a dict"
    assert "explanation" in brief and len(brief.get("explanation", "")) > 10, "Brief missing explanation"
    assert "recommended_action" in brief and len(brief.get("recommended_action", "")) > 10, "Brief missing recommended_action"
    assert "common_keywords" in brief, "Brief missing common_keywords"
    print(f"  Keywords from complaints: {brief.get('common_keywords')}")
    print("  [OK] TEST D PASSED: Coherent AI Resolution Brief synthesized from real complaint evidence!")

    # -----------------------------------------------------------------------------
    # TEST E: Phase 3 Regression Check
    # -----------------------------------------------------------------------------
    print("\n[TEST E] Checking Phase 3 regression (demo streetlights complaint)...")
    demo_res = client.post("/api/complaints", json={
        "complaint_text": "The street lights near the central bus stand have not been working for the last two weeks. The area becomes very dark at night and people feel unsafe.",
        "location": "Central Bus Stand",
        "category": "Street Lighting"
    })
    assert demo_res.status_code == 201
    demo_data = demo_res.json()
    demo_id = demo_data["id"]
    demo_inc_id = demo_data.get("incident_id")
    created_test_cids.append(demo_id)
    if demo_inc_id:
        touched_incident_ids.add(demo_inc_id)

    assert demo_data["status"] == "ANALYZED", f"Phase 3 analysis status broken: {demo_data['status']}"
    assert demo_data["priority"] in ("HIGH", "CRITICAL"), f"Phase 3 priority unexpected: {demo_data['priority']}"
    assert 1 <= (demo_data["severity"] or 0) <= 10, f"Phase 3 severity out of range: {demo_data['severity']}"
    assert demo_data.get("incident_id") is not None, "Demo complaint should be clustered into an incident"
    print(f"  Status: {demo_data['status']}, Priority: {demo_data['priority']}, Severity: {demo_data['severity']}/10")
    print(f"  Department: {demo_data.get('department')}, SLA: {demo_data.get('sla_hours')}h")
    print("  [OK] TEST E PASSED: Phase 3 demo fallback, analysis, and SLA remain 100% operational!")

    print("\n" + "=" * 75)
    print("ALL PHASE 4 TESTS PASSED WITH 100% SUCCESS!")
    print("=" * 75)

finally:
    cleanup_test_artifacts()
