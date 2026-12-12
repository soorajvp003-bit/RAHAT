import sys
sys.path.insert(0, '.')
from datetime import datetime, timezone, timedelta
from dotenv import load_dotenv
load_dotenv('.env')
from app.core.supabase import get_supabase_client
from app.services.clustering_service import (
    calculate_incident_trend,
    generate_ai_resolution_brief
)

db = get_supabase_client()

print("=" * 70)
print("RESETTING DATABASE TO PRISTINE PHASE 5 BASELINE (28 COMPLAINTS / 8 INCIDENTS)")
print("=" * 70)

# 1. Identify all complaints and timeline
all_c = db.table("complaints").select("id, complaint_text, location, category, incident_id, created_at").execute().data or []
timeline = db.table("complaint_timeline").select("id, complaint_id, actor, action").execute().data or []

seed_ids = set()
for t in timeline:
    if t.get("actor") == "CIVICAI_DEMO_SEED" or t.get("action") == "DEMO_SEED_MARKER":
        seed_ids.add(t["complaint_id"])

test_complaints = [c for c in all_c if c["id"] not in seed_ids]
print(f"Total complaints in DB: {len(all_c)}")
print(f"Phase 5 Seed complaints: {len(seed_ids)}")
print(f"Non-seed test complaints to delete: {len(test_complaints)}")

# Delete non-seed complaints
if test_complaints:
    test_cids = [c["id"] for c in test_complaints]
    db.table("complaints").delete().in_("id", test_cids).execute()
    print(f"  Deleted {len(test_cids)} non-seed test complaints.")

# 2. Reset and assign authentic demo priority, severity, and SLA to all 28 seed complaints
print("\nResetting seed complaints with correct demo priorities, severities, and SLAs...")
ward14_id = "33a77b82-96b3-4b07-aa8c-0d45b075667a"

seed_complaints_rows = [c for c in all_c if c["id"] in seed_ids]
for c in seed_complaints_rows:
    cid = c["id"]
    loc = c.get("location") or ""
    cat = c.get("category") or ""
    txt = c.get("complaint_text") or ""
    c_created = datetime.fromisoformat(c["created_at"].replace("Z", "+00:00"))

    if "Ward 14" in loc or "Ward 14" in txt or cat == "Water Supply":
        prio = "CRITICAL"
        sev = 9
        sla = 12
        dept = "Water Supply"
    elif cat == "Street Lighting" or "Subhash Marg" in loc:
        prio = "HIGH"
        sev = 8
        sla = 48
        dept = "Street Lighting"
    elif cat == "Sanitation & Waste Management" or "Rajiv Gandhi" in loc:
        prio = "MEDIUM"
        sev = 5
        sla = 72
        dept = "Sanitation & Waste Management"
    elif cat == "Roads & Infrastructure" or "NH-7" in loc:
        prio = "HIGH"
        sev = 7
        sla = 48
        dept = "Roads & Infrastructure"
    elif cat == "Drainage & Sewage":
        prio = "HIGH"
        sev = 7
        sla = 48
        dept = "Drainage & Sewage"
    elif cat == "Public Health & Safety":
        prio = "HIGH"
        sev = 8
        sla = 48
        dept = "Public Health & Safety"
    elif cat == "Parks & Environment":
        prio = "LOW"
        sev = 3
        sla = 168
        dept = "Parks & Environment"
    elif cat == "Electricity & Power":
        prio = "HIGH"
        sev = 8
        sla = 48
        dept = "Electricity & Power"
    else:
        prio = "MEDIUM"
        sev = 5
        sla = 48
        dept = cat or "General"

    deadline_iso = (c_created + timedelta(hours=sla)).isoformat()

    db.table("complaints").update({
        "priority": prio,
        "severity": sev,
        "sla_hours": sla,
        "department": dept,
        "deadline": deadline_iso,
        "status": "SUBMITTED",
        "assigned_department": None,
        "assigned_officer": None,
        "resolved_at": None,
        "escalation_status": "WITHIN_SLA"
    }).eq("id", cid).execute()

# Clean up test action timeline events on seed complaints
test_timeline_events = [t["id"] for t in timeline if t.get("actor") not in ("CIVICAI_DEMO_SEED", "CITIZEN", "GEMINI_AI", "CIVICAI_CLUSTERING")]
if test_timeline_events:
    db.table("complaint_timeline").delete().in_("id", test_timeline_events).execute()
    print(f"  Cleaned up {len(test_timeline_events)} non-seed timeline events.")

# 3. Clean up empty ephemeral incident rows
all_inc = db.table("incidents").select("id, title").execute().data or []
for inc in all_inc:
    count_res = db.table("complaints").select("id", count="exact").eq("incident_id", inc["id"]).execute()
    count = count_res.count or 0
    if count == 0:
        db.table("incidents").delete().eq("id", inc["id"]).execute()
        print(f"  Deleted empty incident: {inc['id'][:8]} ({inc.get('title')})")

# 4. Resync all remaining persistent incidents with natural severity calculation
remaining_inc = db.table("incidents").select("*").execute().data or []
print(f"\nResyncing {len(remaining_inc)} persistent incidents...")
for inc in remaining_inc:
    inc_id = inc["id"]
    comp_res = db.table("complaints")\
        .select("id, complaint_text, location, priority, severity, created_at")\
        .eq("incident_id", inc_id)\
        .order("created_at", desc=False)\
        .execute()
    comps = comp_res.data or []
    dates = sorted([c["created_at"] for c in comps if c.get("created_at")])
    trend_pct = calculate_incident_trend(comps)
    max_severity = max([c.get("severity") or 5 for c in comps]) if comps else 5
    brief = generate_ai_resolution_brief(
        department=inc.get("department", "General"),
        location_ward=inc.get("location_ward"),
        complaints=comps,
        trend_pct=trend_pct
    )
    db.table("incidents").update({
        "complaint_count": len(comps),
        "severity": max_severity,
        "first_seen": dates[0] if dates else inc["first_seen"],
        "last_seen": dates[-1] if dates else inc["last_seen"],
        "trend_pct": trend_pct,
        "ai_brief": brief
    }).eq("id", inc_id).execute()
    print(f"  - {inc.get('department')} ({inc_id[:8]}): count={len(comps)}, severity={max_severity}/10, trend=+{trend_pct}%")

# 5. Final verification
final_comps = db.table("complaints").select("id, priority, severity, sla_hours").execute().data or []
final_incs = db.table("incidents").select("id, title, severity, complaint_count, first_seen, last_seen, trend_pct").execute().data or []
ward14 = next(i for i in final_incs if i["id"] == ward14_id)

w14_comps = db.table("complaints").select("id, priority, severity, sla_hours").eq("incident_id", ward14_id).execute().data or []

print("\n" + "=" * 70)
print("FINAL BASELINE AUDIT")
print("=" * 70)
print(f"Total Complaints: {len(final_comps)} (Expected: 28)")
print(f"Total Incidents:  {len(final_incs)} (Expected: 8)")
print(f"\nWard 14 Incident ({ward14_id}):")
print(f"  Count:      {ward14['complaint_count']} (Expected: 18)")
print(f"  Severity:   {ward14['severity']} (Expected: 9)")
print(f"  First Seen: {ward14['first_seen']}")
print(f"  Last Seen:  {ward14['last_seen']}")
print(f"  Trend %:    {ward14['trend_pct']}% (Expected: 57.14%)")

w14_prios = set(c["priority"] for c in w14_comps)
w14_sevs = set(c["severity"] for c in w14_comps)
w14_slas = set(c["sla_hours"] for c in w14_comps)

print(f"\nWard 14 Complaints Attributes ({len(w14_comps)} items):")
print(f"  Distinct Priorities: {w14_prios} (Expected: {{'CRITICAL'}})")
print(f"  Distinct Severities: {w14_sevs} (Expected: {{9}})")
print(f"  Distinct SLAs:       {w14_slas} (Expected: {{12}})")

assert len(final_comps) == 28, f"Expected 28 complaints, got {len(final_comps)}"
assert len(final_incs) == 8, f"Expected 8 incidents, got {len(final_incs)}"
assert ward14["complaint_count"] == 18, f"Expected 18 Ward 14 complaints, got {ward14['complaint_count']}"
assert ward14["severity"] == 9, f"Expected Incident severity 9, got {ward14['severity']}"
assert ward14["trend_pct"] == 57.14, f"Expected 57.14%, got {ward14['trend_pct']}"
assert w14_prios == {"CRITICAL"}, f"Expected all CRITICAL, got {w14_prios}"
assert w14_sevs == {9}, f"Expected all severity 9, got {w14_sevs}"
assert w14_slas == {12}, f"Expected all SLA 12h, got {w14_slas}"

print("\n[OK] DATABASE IS PRISTINE, WARD 14 IS CRITICAL (SEVERITY 9/10), READY FOR DEMO!")
