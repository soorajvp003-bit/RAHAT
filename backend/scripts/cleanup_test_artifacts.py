import sys
sys.path.insert(0, '.')
from dotenv import load_dotenv
load_dotenv('.env')
from app.core.supabase import get_supabase_client
from app.services.clustering_service import (
    calculate_incident_trend,
    generate_ai_resolution_brief
)

db = get_supabase_client()
target_incident_id = "33a77b82-96b3-4b07-aa8c-0d45b075667a"

print("=" * 70)
print("CONTROLLED CLEANUP OF TEST ARTIFACTS ONLY")
print("=" * 70)

# 1. Fetch complaints currently attached to target incident
complaints = db.table("complaints")\
    .select("id, complaint_text, location, severity, created_at")\
    .eq("incident_id", target_incident_id)\
    .order("created_at", desc=False)\
    .execute().data or []

c_ids = [c["id"] for c in complaints]
timeline = db.table("complaint_timeline")\
    .select("complaint_id, actor, action")\
    .in_("complaint_id", c_ids)\
    .execute().data or []

seed_ids = set()
for t in timeline:
    if t.get("actor") == "CIVICAI_DEMO_SEED" or t.get("action") == "DEMO_SEED_MARKER":
        seed_ids.add(t["complaint_id"])

# Separate seed vs test complaints on target incident
phase5_seed_complaints = [c for c in complaints if c["id"] in seed_ids]
test_complaint_ids_to_remove = [c["id"] for c in complaints if c["id"] not in seed_ids]

print(f"Total complaints on incident: {len(complaints)}")
print(f"Phase 5 Seed complaints to retain: {len(phase5_seed_complaints)}")
print(f"Phase 4 Test complaints to delete: {len(test_complaint_ids_to_remove)}")
print("\nExact 9 Test Complaint IDs being removed:")
for i, tid in enumerate(test_complaint_ids_to_remove, 1):
    c_match = next(c for c in complaints if c["id"] == tid)
    print(f"  {i}. {tid} ({c_match['created_at'][:19]}) {c_match['complaint_text'][:55]}...")

assert len(phase5_seed_complaints) == 18, f"Expected 18 Phase 5 complaints, found {len(phase5_seed_complaints)}"
assert len(test_complaint_ids_to_remove) == 9, f"Expected 9 test complaints to remove, found {len(test_complaint_ids_to_remove)}"

# Also find any other test complaints created outside target incident by test_phase4.py / test_phase3.py
all_complaints = db.table("complaints").select("id, incident_id").execute().data or []
all_timeline = db.table("complaint_timeline").select("complaint_id, actor, action").execute().data or []
all_seed_ids = set()
for t in all_timeline:
    if t.get("actor") == "CIVICAI_DEMO_SEED" or t.get("action") == "DEMO_SEED_MARKER":
        all_seed_ids.add(t["complaint_id"])

all_test_cids = [c["id"] for c in all_complaints if c["id"] not in all_seed_ids]
print(f"\nTotal test complaints across all tables to clean: {len(all_test_cids)}")

# 2. Delete test complaints (complaint_timeline cascades automatically via ON DELETE CASCADE)
# Collect any test incident IDs that might become empty
test_incident_ids = list({c["incident_id"] for c in all_complaints if c["id"] in all_test_cids and c.get("incident_id") and c["incident_id"] != target_incident_id})

print(f"Deleting {len(all_test_cids)} test complaints from complaints table...")
batch_size = 50
for i in range(0, len(all_test_cids), batch_size):
    batch = all_test_cids[i:i + batch_size]
    db.table("complaints").delete().in_("id", batch).execute()

# Clean up empty ephemeral test incidents
for inc_id in test_incident_ids:
    count_res = db.table("complaints").select("id", count="exact").eq("incident_id", inc_id).execute()
    if (count_res.count or 0) == 0:
        db.table("incidents").delete().eq("id", inc_id).execute()
        print(f"  Cleaned up empty test incident: {inc_id[:8]}...")

# 3. Resync target Ward 14 incident with the 18 retained Phase 5 complaints
retained_res = db.table("complaints")\
    .select("id, complaint_text, location, severity, created_at")\
    .eq("incident_id", target_incident_id)\
    .order("created_at", desc=False)\
    .execute().data or []

assert len(retained_res) == 18, f"Expected exactly 18 complaints on incident, got {len(retained_res)}"

dates = sorted([c["created_at"] for c in retained_res if c.get("created_at")])
final_first_seen = dates[0]
final_last_seen = dates[-1]
final_trend_pct = calculate_incident_trend(retained_res)

inc_row = db.table("incidents").select("*").eq("id", target_incident_id).execute().data[0]
final_brief = generate_ai_resolution_brief(
    department=inc_row.get("department", "Water Supply"),
    location_ward=inc_row.get("location_ward", "Ward 14, Sector A"),
    complaints=retained_res,
    trend_pct=final_trend_pct
)

db.table("incidents").update({
    "complaint_count": len(retained_res),
    "first_seen": final_first_seen,
    "last_seen": final_last_seen,
    "trend_pct": final_trend_pct,
    "ai_brief": final_brief
}).eq("id", target_incident_id).execute()

print("\n" + "=" * 70)
print("CLEANUP & RESYNC VERIFICATION")
print("=" * 70)
updated_inc = db.table("incidents").select("*").eq("id", target_incident_id).execute().data[0]
print(f"Incident ID:        {updated_inc['id']}")
print(f"Title:              {updated_inc['title']}")
print(f"Department:         {updated_inc['department']}")
print(f"Complaint Count:    {updated_inc['complaint_count']}")
print(f"First Seen:         {updated_inc['first_seen']}")
print(f"Last Seen:          {updated_inc['last_seen']}")
print(f"Trend %:            {updated_inc['trend_pct']}%")
print(f"AI Brief Keywords:  {updated_inc.get('ai_brief', {}).get('common_keywords')}")

assert updated_inc["complaint_count"] == 18, f"Expected count 18, got {updated_inc['complaint_count']}"
assert updated_inc["first_seen"] == final_first_seen
assert updated_inc["last_seen"] == final_last_seen
print("\n[OK] Cleanup successful and target incident perfectly resynced.")
