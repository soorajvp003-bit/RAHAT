import httpx
import json
import sys
sys.path.insert(0, '.')
from app.core.supabase import get_supabase_client

client = httpx.Client(base_url="http://127.0.0.1:8000", timeout=30.0)
supabase = get_supabase_client()

print("=" * 70)
print("CIVICAI PHASE 3: AI ANALYSIS TEST SUITE")
print("=" * 70)

created_test_cids = []
touched_incident_ids = set()

def teardown():
    if not created_test_cids or not supabase:
        return
    print("\n[TEARDOWN] Cleaning up Phase 3 test complaints...")
    try:
        supabase.table("complaints").delete().in_("id", created_test_cids).execute()
        print(f"  Deleted {len(created_test_cids)} test complaints.")
        for inc_id in touched_incident_ids:
            count_res = supabase.table("complaints").select("id", count="exact").eq("incident_id", inc_id).execute()
            if (count_res.count or 0) == 0:
                supabase.table("incidents").delete().eq("id", inc_id).execute()
                print(f"  Cleaned up empty test incident: {inc_id[:8]}...")
    except Exception as e:
        print(f"  [WARN] Teardown error: {e}")

try:
    # 1. Test Demo complaint (Fallback trigger)
    demo_payload = {
        "complaint_text": "The street lights near the central bus stand have not been working for the last two weeks. The area becomes very dark at night and people feel unsafe.",
        "location": "Central Bus Stand",
        "category": "Street Lighting"
    }
    res_demo = client.post("/api/complaints", json=demo_payload)
    print("Demo Complaint POST Status:", res_demo.status_code)
    assert res_demo.status_code == 201, f"Failed to create demo complaint: {res_demo.text}"
    demo_data = res_demo.json()
    created_test_cids.append(demo_data["id"])
    if demo_data.get("incident_id"):
        touched_incident_ids.add(demo_data["incident_id"])

    print("Analyzed Demo Complaint Response:\n", json.dumps(demo_data, indent=2))

    assert demo_data["status"] == "ANALYZED", f"Expected ANALYZED, got {demo_data.get('status')}"
    assert demo_data["priority"] == "HIGH", f"Expected HIGH, got {demo_data.get('priority')}"
    assert demo_data["is_fallback"] is True, f"Expected is_fallback=True, got {demo_data.get('is_fallback')}"
    assert demo_data["severity"] == 8, f"Expected severity 8, got {demo_data.get('severity')}"

    # 2. Test fetching with timeline
    get_res = client.get(f"/api/complaints/{demo_data['id']}")
    assert get_res.status_code == 200
    timeline = get_res.json().get("timeline", [])
    print(f"\nTimeline Events ({len(timeline)} items):")
    for event in timeline:
        print(f"  - [{event['actor']}] {event['action']}: {event['description']}")

    # 3. Test explicit /analyze route
    analyze_res = client.post(f"/api/complaints/{demo_data['id']}/analyze")
    print("\nExplicit /analyze status:", analyze_res.status_code)
    assert analyze_res.status_code == 200
    print("Recommended Action:", analyze_res.json()["recommended_action"])

    # 4. Test non-demo complaint without key (should NOT fake fallback)
    non_demo_payload = {
        "complaint_text": "Random tree branch fell over my fence during storm.",
        "location": "Ward 3",
        "category": "Parks & Environment"
    }
    non_demo_res = client.post("/api/complaints", json=non_demo_payload)
    print("\nNon-demo Complaint POST Status:", non_demo_res.status_code)
    assert non_demo_res.status_code == 201
    non_demo_data = non_demo_res.json()
    created_test_cids.append(non_demo_data["id"])
    if non_demo_data.get("incident_id"):
        touched_incident_ids.add(non_demo_data["incident_id"])

    print("Non-demo status:", non_demo_data.get("status"))
    assert non_demo_data.get("status") == "SUBMITTED", "Non-demo complaint should remain SUBMITTED when key is missing"
    assert non_demo_data.get("is_fallback", False) is False, "Non-demo complaint must not fake fallback"

    print("\nALL PHASE 3 BACKEND TESTS PASSED SUCCESSFULLY!")

finally:
    teardown()
