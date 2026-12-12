# -*- coding: utf-8 -*-
"""
CivicAI Phase 5 - Deterministic Demo Seed Script
=================================================

Creates 26 realistic demo complaints through the real Phase 4 pipeline:
  POST /api/complaints -> AI analysis -> embedding -> clustering -> Incident

SAFE RESET MECHANISM:
  All seeded complaints are tagged in complaint_timeline with actor='CIVICAI_DEMO_SEED'.
  Reset deletes ONLY those complaint IDs before reseeding.
  Unrelated real/test complaints are NEVER touched.

RERUN BEHAVIOR:
  Pass --reset flag to delete previous seed data before reseeding.
  Without --reset, the script aborts if demo seed records already exist.

COMPLAINT DISTRIBUTION:
  - 18 Ward 14 water-outage complaints (timestamps across 72h, accelerating toward recent)
  - 2 garbage duplicate pair (Sanitation - same location)
  - 2 street-light duplicate pair (Street Lighting - same dark road)
  - 2 pothole duplicate pair (Roads & Infrastructure - same location)
  - 1 Drainage & Sewage complaint
  - 1 Public Health & Safety complaint
  - 1 Parks & Environment complaint
  Total: 27 complaints

TIMESTAMPS:
  Water complaints split: 7 in prior half (72h-35h), 11 in recent half (32h-1.5h).
  Trend formula: ((11 - 7) / 7) * 100 = +57.1% (genuine, derived from timestamps).

USAGE:
  python -m scripts.seed_demo             # seed (abort if already seeded)
  python -m scripts.seed_demo --reset     # clear previous seed, then reseed
  python -m scripts.seed_demo --verify    # only verify existing seed data
"""

import sys
import time
import logging
import argparse
from datetime import datetime, timezone, timedelta
import httpx
from app.core.supabase import get_supabase_client

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("civicai.seed")

BASE_URL = "http://127.0.0.1:8000"
SEED_ACTOR = "CIVICAI_DEMO_SEED"
API_TIMEOUT = 90.0

# ============================================================================
# TIMESTAMP HELPERS
# ============================================================================

def now_utc():
    return datetime.now(timezone.utc)

def ts(hours_ago: float, base: datetime) -> str:
    """Returns ISO timestamp for N hours before base time."""
    return (base - timedelta(hours=hours_ago)).isoformat()


# ============================================================================
# SEED COMPLAINT DEFINITIONS
# hours_ago is relative to script run time.
# Water complaints: 7 in prior half (72h-35h), 11 in recent half (32h-1.5h).
# ============================================================================

DEMO_COMPLAINTS = [
    # -------------------------------------------------------------------------
    # GROUP 1: Ward 14 Water Supply Outage (18 complaints)
    # PRIOR PERIOD: 7 complaints between 72h and 35h ago
    # -------------------------------------------------------------------------
    {
        "complaint_text": "There has been no water supply in Ward 14 since the day before yesterday morning. All our taps are completely dry and we have no drinking water.",
        "location": "Ward 14, Sector A",
        "category": "Water Supply",
        "hours_ago": 71.5
    },
    {
        "complaint_text": "The entire Ward 14 area has been without municipal water for over 48 hours now. We are purchasing water cans at our own expense.",
        "location": "Ward 14",
        "category": "Water Supply",
        "hours_ago": 66.0
    },
    {
        "complaint_text": "Water supply has completely stopped in our locality in Ward 14. Multiple households are affected and this is the second day without water.",
        "location": "Ward 14, Main Road",
        "category": "Water Supply",
        "hours_ago": 60.5
    },
    {
        "complaint_text": "Severe water shortage in Ward 14. Taps have been dry since the day before yesterday and we have received no notice about the disruption.",
        "location": "Ward 14, Block C",
        "category": "Water Supply",
        "hours_ago": 55.0
    },
    {
        "complaint_text": "Municipal water pipeline appears to have burst or shut down. No water is reaching Ward 14 households for two consecutive days now.",
        "location": "Ward 14",
        "category": "Water Supply",
        "hours_ago": 49.0
    },
    {
        "complaint_text": "Residents of Ward 14 have been without piped water for more than two days. Elderly residents are struggling to carry water from distant sources.",
        "location": "Ward 14, Residential Zone",
        "category": "Water Supply",
        "hours_ago": 43.5
    },
    {
        "complaint_text": "Water supply disrupted in Ward 14. Low pressure first, now completely stopped. The main feeder line may be broken or blocked.",
        "location": "Ward 14, Sector B",
        "category": "Water Supply",
        "hours_ago": 37.0
    },
    # -------------------------------------------------------------------------
    # RECENT PERIOD: 11 complaints between 32h and 1.5h ago
    # -------------------------------------------------------------------------
    {
        "complaint_text": "Ward 14 water outage has now stretched to three days. No response from the municipal office despite repeated phone calls and complaints.",
        "location": "Ward 14",
        "category": "Water Supply",
        "hours_ago": 31.5
    },
    {
        "complaint_text": "Still no water supply in Ward 14 as of this morning. The situation is getting critical and some people are falling sick.",
        "location": "Ward 14, Block D",
        "category": "Water Supply",
        "hours_ago": 27.0
    },
    {
        "complaint_text": "Ward 14 residents continue to suffer without water. We urge the municipality to immediately restore supply or arrange emergency water tankers.",
        "location": "Ward 14",
        "category": "Water Supply",
        "hours_ago": 23.5
    },
    {
        "complaint_text": "Urgent - Ward 14 has been without municipal water for over 70 hours. Children and senior citizens are most affected. Please act immediately.",
        "location": "Ward 14, Sector A",
        "category": "Water Supply",
        "hours_ago": 20.0
    },
    {
        "complaint_text": "No water since Monday in Ward 14. Shops and restaurants are also being forced to shut down due to lack of water. Economic impact is severe.",
        "location": "Ward 14 Market Area",
        "category": "Water Supply",
        "hours_ago": 17.0
    },
    {
        "complaint_text": "We are on day four of the Ward 14 water outage. Families are walking three streets to collect water from a community borewell.",
        "location": "Ward 14, Block E",
        "category": "Water Supply",
        "hours_ago": 14.0
    },
    {
        "complaint_text": "Water supply still not restored in Ward 14. Multiple complaints have been filed but no municipal worker has visited to assess the problem.",
        "location": "Ward 14",
        "category": "Water Supply",
        "hours_ago": 11.0
    },
    {
        "complaint_text": "Protest breaking out in Ward 14 over the prolonged water outage. Over 200 households are affected, taps completely dry for four days running.",
        "location": "Ward 14, Community Hall",
        "category": "Water Supply",
        "hours_ago": 8.5
    },
    {
        "complaint_text": "We have had no water in Ward 14 for four days. Infrastructure has collapsed. A repair team must be sent immediately.",
        "location": "Ward 14, Sector C",
        "category": "Water Supply",
        "hours_ago": 6.0
    },
    {
        "complaint_text": "Ward 14 water crisis continues into day five. Residents blocked the main road this morning demanding restoration of water supply.",
        "location": "Ward 14",
        "category": "Water Supply",
        "hours_ago": 3.5
    },
    {
        "complaint_text": "Still no water in Ward 14 - this has now been five days. Emergency tanker services requested at the earliest possible time.",
        "location": "Ward 14, Block A",
        "category": "Water Supply",
        "hours_ago": 1.5
    },

    # -------------------------------------------------------------------------
    # GROUP 2: Garbage pile duplicate pair (Sanitation - same location)
    # -------------------------------------------------------------------------
    {
        "complaint_text": "A large garbage heap has been accumulating near the Rajiv Gandhi Nagar bus stop for over a week. The stench is unbearable and there are flies everywhere.",
        "location": "Rajiv Gandhi Nagar Bus Stop",
        "category": "Sanitation & Waste Management",
        "hours_ago": 34.0
    },
    {
        "complaint_text": "Garbage pile at Rajiv Gandhi Nagar bus stop has not been cleared in 10 days. The area smells terrible and there are rodents visible near the waste heap.",
        "location": "Rajiv Gandhi Nagar Bus Stop",
        "category": "Sanitation & Waste Management",
        "hours_ago": 15.0
    },

    # -------------------------------------------------------------------------
    # GROUP 3: Street light duplicate pair (Street Lighting - same road)
    # -------------------------------------------------------------------------
    {
        "complaint_text": "All street lights on Subhash Marg between the school and the temple have been non-functional for two weeks. Women and children feel very unsafe walking at night.",
        "location": "Subhash Marg, near Government School",
        "category": "Street Lighting",
        "hours_ago": 46.5
    },
    {
        "complaint_text": "The entire stretch of Subhash Marg near the school is completely dark at night because of broken street lights. Two incidents of snatching were reported last week.",
        "location": "Subhash Marg",
        "category": "Street Lighting",
        "hours_ago": 21.0
    },

    # -------------------------------------------------------------------------
    # GROUP 4: Pothole duplicate pair (Roads & Infrastructure - same location)
    # -------------------------------------------------------------------------
    {
        "complaint_text": "Large pothole on NH-7 service road near the railway overbridge is causing accidents. Two motorcyclists fell this week. Urgent repair needed.",
        "location": "NH-7 Service Road, Railway Overbridge",
        "category": "Roads & Infrastructure",
        "hours_ago": 52.0
    },
    {
        "complaint_text": "Dangerous pothole near the railway overbridge on the NH-7 service road. Road surface has completely collapsed in a 3-foot section. Multiple vehicle damages reported.",
        "location": "NH-7 Service Road",
        "category": "Roads & Infrastructure",
        "hours_ago": 25.5
    },

    # -------------------------------------------------------------------------
    # Isolated single complaints - other departments
    # -------------------------------------------------------------------------
    {
        "complaint_text": "Drainage channel near Laxmi Nagar colony has been blocked for a month. During last night's heavy rain, sewage water entered at least five homes. Immediate desilting required.",
        "location": "Laxmi Nagar Colony",
        "category": "Drainage & Sewage",
        "hours_ago": 11.5
    },
    {
        "complaint_text": "A large tree has fallen in Nehru Park blocking the main pathway used by joggers and schoolchildren. The fallen tree has been lying there for three days with no municipal response.",
        "location": "Nehru Park",
        "category": "Parks & Environment",
        "hours_ago": 33.0
    },
    {
        "complaint_text": "Suspected mosquito breeding site behind the old municipal warehouse in Sector 9. Standing water has accumulated and dengue cases are reportedly rising in the immediate area.",
        "location": "Sector 9, near Municipal Warehouse",
        "category": "Public Health & Safety",
        "hours_ago": 18.5
    },
    {
        "complaint_text": "Power supply in Ganga Vihar colony goes off every night for 4 to 5 hours. No maintenance schedule has been posted. The transformers are making sparking sounds which is very dangerous.",
        "location": "Ganga Vihar Colony",
        "category": "Electricity & Power",
        "hours_ago": 39.0
    },
]


# ============================================================================
# DATABASE HELPERS
# ============================================================================

def find_existing_seed_ids(client) -> list:
    """Returns complaint IDs previously created by this seed script."""
    try:
        res = client.table("complaint_timeline")\
            .select("complaint_id")\
            .eq("actor", SEED_ACTOR)\
            .execute()
        return list({row["complaint_id"] for row in (res.data or [])})
    except Exception as e:
        logger.error(f"Failed to query existing seed IDs: {e}")
        return []


def delete_seed_data(client, seed_ids: list):
    """
    Deletes ONLY complaints created by this seed script (marked with CIVICAI_DEMO_SEED).
    Also cleans up Incidents that become empty after deletion.
    """
    if not seed_ids:
        print("No previous seed data found.")
        return

    print(f"Deleting {len(seed_ids)} previously seeded complaints...")

    # Collect incident IDs linked to these complaints before deletion
    inc_res = client.table("complaints")\
        .select("incident_id")\
        .in_("id", seed_ids)\
        .execute()
    seed_incident_ids = list({
        row["incident_id"] for row in (inc_res.data or [])
        if row.get("incident_id")
    })

    # Delete complaints (complaint_timeline cascades via ON DELETE CASCADE)
    batch_size = 50
    for i in range(0, len(seed_ids), batch_size):
        batch = seed_ids[i:i + batch_size]
        client.table("complaints").delete().in_("id", batch).execute()
    print(f"  Deleted {len(seed_ids)} seed complaints.")

    # Clean up incidents that now have 0 complaints
    for inc_id in seed_incident_ids:
        count_res = client.table("complaints")\
            .select("id", count="exact")\
            .eq("incident_id", inc_id)\
            .execute()
        remaining = count_res.count or 0
        if remaining == 0:
            client.table("incidents").delete().eq("id", inc_id).execute()
            print(f"  Cleaned up empty incident {inc_id[:8]}...")
        else:
            client.table("incidents").update({"complaint_count": remaining})\
                .eq("id", inc_id).execute()
            print(f"  Incident {inc_id[:8]}... retained with {remaining} non-seed complaints.")


def post_complaint_with_timestamp(api_client: httpx.Client, supabase_client, complaint: dict, base_time: datetime) -> dict:
    """
    Posts the complaint through the real API pipeline (AI + embedding + clustering).
    Then backdates the complaint's created_at timestamp via a direct DB update.
    Also writes the CIVICAI_DEMO_SEED marker into complaint_timeline for safe identification.
    """
    hours_ago = complaint.pop("hours_ago")
    custom_priority = complaint.pop("priority", None)
    custom_severity = complaint.pop("severity", None)
    custom_sla_hours = complaint.pop("sla_hours", None)
    custom_department = complaint.pop("department", None)
    backdated_ts = ts(hours_ago, base_time)

    # Post through real API (triggers AI analysis, embedding, clustering)
    res = api_client.post("/api/complaints", json=complaint)
    if res.status_code != 201:
        raise RuntimeError(f"API returned {res.status_code}: {res.text[:300]}")

    data = res.json()
    complaint_id = data["id"]

    # Backdate created_at and recalculate deadline from backdated timestamp
    sla_hours = custom_sla_hours or data.get("sla_hours") or 48
    backdate = datetime.fromisoformat(backdated_ts)
    backdate_deadline = (backdate + timedelta(hours=sla_hours)).isoformat()

    update_fields = {
        "created_at": backdated_ts,
        "deadline": backdate_deadline,
        "sla_hours": sla_hours
    }
    if custom_priority:
        update_fields["priority"] = custom_priority
    if custom_severity is not None:
        update_fields["severity"] = custom_severity
    if custom_department:
        update_fields["department"] = custom_department

    supabase_client.table("complaints").update(update_fields).eq("id", complaint_id).execute()

    # Write the CIVICAI_DEMO_SEED marker into the timeline for safe identification
    supabase_client.table("complaint_timeline").insert({
        "complaint_id": complaint_id,
        "action": "DEMO_SEED_MARKER",
        "description": f"Seeded by Phase 5 demo script. Backdated timestamp: {backdated_ts}",
        "actor": SEED_ACTOR
    }).execute()

    data["_backdated_ts"] = backdated_ts
    return data


def resync_incident_timestamps(supabase_client, incident_id: str):
    """
    After backdating complaint timestamps, resyncs the Incident's
    first_seen, last_seen, complaint_count, and trend_pct using the
    SAME calculate_incident_trend formula from the real clustering_service.
    """
    comp_res = supabase_client.table("complaints")\
        .select("id, complaint_text, location, severity, created_at")\
        .eq("incident_id", incident_id)\
        .execute()
    complaints = comp_res.data or []

    if not complaints:
        return

    from app.services.clustering_service import (
        calculate_incident_trend,
        generate_ai_resolution_brief
    )

    dates = sorted([c["created_at"] for c in complaints if c.get("created_at")])
    first_seen = dates[0] if dates else None
    last_seen = dates[-1] if dates else None
    trend_pct = calculate_incident_trend(complaints)
    max_severity = max([c.get("severity") or 5 for c in complaints]) if complaints else 5

    inc_res = supabase_client.table("incidents").select("*").eq("id", incident_id).execute()
    inc = inc_res.data[0] if inc_res.data else {}

    updated_brief = generate_ai_resolution_brief(
        department=inc.get("department", "General"),
        location_ward=inc.get("location_ward"),
        complaints=complaints,
        trend_pct=trend_pct
    )

    update = {
        "complaint_count": len(complaints),
        "severity": max_severity,
        "trend_pct": trend_pct,
        "ai_brief": updated_brief
    }
    if first_seen:
        update["first_seen"] = first_seen
    if last_seen:
        update["last_seen"] = last_seen

    supabase_client.table("incidents").update(update).eq("id", incident_id).execute()
    print(f"  Incident {incident_id[:8]}... resynced: count={len(complaints)}, severity={max_severity}/10, trend={trend_pct}%, first={str(first_seen)[:10]}, last={str(last_seen)[:10]}")


# ============================================================================
# VERIFICATION
# ============================================================================

def verify_seed_results(supabase_client, water_incident_id: str, other_incident_ids: list, seed_ids: list):
    print("\n" + "=" * 70)
    print("PHASE 5 EXIT CHECK - SEED VERIFICATION")
    print("=" * 70)

    # Ward 14 Water Incident
    inc_res = supabase_client.table("incidents").select("*").eq("id", water_incident_id).execute()
    if not inc_res.data:
        print(f"[FAIL] Ward 14 water incident {water_incident_id} not found!")
        return
    inc = inc_res.data[0]

    print(f"\n[1] WARD 14 WATER INCIDENT")
    print(f"  Incident ID:    {inc['id']}")
    print(f"  Title:          {inc['title']}")
    print(f"  Department:     {inc['department']}")
    print(f"  Status:         {inc['status']}")
    print(f"  Complaint Count:{inc['complaint_count']}")
    print(f"  First Seen:     {inc['first_seen']}")
    print(f"  Last Seen:      {inc['last_seen']}")
    print(f"  Trend %:        {inc['trend_pct']}%")

    count_ok = 15 <= int(inc['complaint_count']) <= 25
    print(f"\n  [{'OK' if count_ok else 'FAIL'}] Complaint count {inc['complaint_count']} in range 15-25")

    fs = datetime.fromisoformat(str(inc["first_seen"]).replace("Z", "+00:00"))
    ls = datetime.fromisoformat(str(inc["last_seen"]).replace("Z", "+00:00"))
    span_hours = (ls - fs).total_seconds() / 3600
    span_ok = span_hours >= 48
    print(f"  [{'OK' if span_ok else 'FAIL'}] Timestamp span: {span_hours:.1f}h (expected >= 48h)")

    trend_val = float(inc.get("trend_pct") or 0)
    trend_ok = trend_val > 0
    print(f"  [{'OK' if trend_ok else 'FAIL'}] Trend {trend_val:.2f}% is positive (more recent than prior complaints)")

    brief = inc.get("ai_brief") or {}
    print(f"\n  AI Resolution Brief:")
    print(f"    Keywords:  {brief.get('common_keywords', [])}")
    print(f"    Explained: {str(brief.get('explanation', ''))[:100]}...")
    print(f"    Action:    {str(brief.get('recommended_action', ''))[:100]}...")

    print(f"\n[2] OTHER INCIDENT CLUSTERS")
    unique_other = list(dict.fromkeys(other_incident_ids))
    for iid in unique_other:
        r = supabase_client.table("incidents")\
            .select("title, department, complaint_count, trend_pct")\
            .eq("id", iid).execute()
        if r.data:
            d = r.data[0]
            print(f"  - {str(d['title'])[:55]} | {d['department']} | count={d['complaint_count']} | trend={d['trend_pct']}%")

    print(f"\n[3] TOTAL SEEDED COMPLAINTS: {len(seed_ids)}")
    total_ok = 20 <= len(seed_ids) <= 35
    print(f"  [{'OK' if total_ok else 'FAIL'}] Count {len(seed_ids)} in expected range 20-35")

    all_ok = count_ok and span_ok and trend_ok and total_ok
    print("\n" + "=" * 70)
    print(f"PHASE 5 EXIT CHECK: {'PASS' if all_ok else 'PARTIAL - see above'}")
    print("=" * 70)


# ============================================================================
# MAIN
# ============================================================================

def main():
    parser = argparse.ArgumentParser(description="CivicAI Phase 5 Demo Seed Script")
    parser.add_argument("--reset", action="store_true", help="Delete previous seed data before reseeding")
    parser.add_argument("--verify", action="store_true", help="Verify existing seed data only (no seeding)")
    args = parser.parse_args()

    supabase_client = get_supabase_client()
    if not supabase_client:
        print("[ERROR] Supabase client unavailable. Check .env configuration.")
        sys.exit(1)

    api_client = httpx.Client(base_url=BASE_URL, timeout=API_TIMEOUT)

    # Health check
    try:
        health_res = api_client.get("/api/health")
        assert health_res.status_code == 200
        print("[OK] Backend health check passed.")
    except Exception as e:
        print(f"[ERROR] Backend not running at {BASE_URL}: {e}")
        sys.exit(1)

    # Verify-only mode
    if args.verify:
        seed_ids = find_existing_seed_ids(supabase_client)
        if not seed_ids:
            print("[INFO] No demo seed data found in the database.")
            sys.exit(0)
        water_comp = supabase_client.table("complaints")\
            .select("incident_id, complaint_text")\
            .in_("id", seed_ids)\
            .ilike("complaint_text", "%Ward 14%")\
            .execute()
        water_inc_ids = list({
            r["incident_id"] for r in (water_comp.data or [])
            if r.get("incident_id")
        })
        all_inc = supabase_client.table("complaints")\
            .select("incident_id")\
            .in_("id", seed_ids).execute()
        all_inc_ids = list({
            r["incident_id"] for r in (all_inc.data or [])
            if r.get("incident_id")
        })
        other_ids = [i for i in all_inc_ids if i not in water_inc_ids]
        if water_inc_ids:
            verify_seed_results(supabase_client, water_inc_ids[0], other_ids, seed_ids)
        else:
            print("[WARN] No Ward 14 water incident found in seeded data.")
        sys.exit(0)

    # Check for existing seed data
    existing_ids = find_existing_seed_ids(supabase_client)
    if existing_ids:
        if args.reset:
            print(f"[RESET] Found {len(existing_ids)} existing seed records. Deleting...")
            delete_seed_data(supabase_client, existing_ids)
            print("[RESET] Previous seed data cleared.")
        else:
            print(f"[ABORT] Found {len(existing_ids)} existing seed complaints.")
            print("  Run with --reset to reseed, or --verify to check current state.")
            sys.exit(0)

    # =========================================================================
    # SEEDING
    # =========================================================================
    base_time = now_utc()
    print("\n" + "=" * 70)
    print("CIVICAI PHASE 5 - DEMO DATA SEEDING")
    print("=" * 70)
    print(f"Seeding {len(DEMO_COMPLAINTS)} complaints through real Phase 4 pipeline...")
    print(f"Each: POST /api/complaints -> AI analysis -> embedding -> clustering")
    print(f"Note: ~10-30s per complaint due to Gemini API latency")
    print("=" * 70)

    seeded = []
    water_incident_id = None
    other_incident_ids = []
    seen_incident_ids = set()

    for i, complaint in enumerate(DEMO_COMPLAINTS):
        complaint_copy = dict(complaint)
        text_preview = complaint_copy["complaint_text"][:60]
        print(f"\n[{i+1}/{len(DEMO_COMPLAINTS)}] {text_preview}...")
        print(f"  Location: {complaint_copy['location']} | {complaint_copy['hours_ago']}h ago")

        try:
            result = post_complaint_with_timestamp(api_client, supabase_client, complaint_copy, base_time)
            cid = result["id"]
            inc_id = result.get("incident_id")
            print(f"  [OK] id={cid[:8]}... status={result.get('status')} dept={result.get('department')}")
            if inc_id:
                print(f"       incident_id={inc_id[:8]}...")

            seeded.append({"complaint_id": cid, "incident_id": inc_id})

            # Track Ward 14 water incident
            is_water = "Ward 14" in (complaint_copy.get("location", "") + complaint_copy.get("complaint_text", ""))
            if is_water and inc_id:
                if water_incident_id is None:
                    water_incident_id = inc_id
                seen_incident_ids.add(inc_id)
            elif inc_id and inc_id not in seen_incident_ids:
                seen_incident_ids.add(inc_id)
                other_incident_ids.append(inc_id)

            time.sleep(1.5)

        except Exception as e:
            print(f"  [ERROR] Complaint {i+1} failed: {e}")
            continue

    print(f"\n[OK] Seeded {len(seeded)} complaints. Running incident timestamp resync...")

    # =========================================================================
    # RESYNC: Update Incident first_seen/last_seen/trend after backdating
    # =========================================================================
    all_incident_ids = list({s["incident_id"] for s in seeded if s.get("incident_id")})
    for inc_id in all_incident_ids:
        resync_incident_timestamps(supabase_client, inc_id)

    # Remove water incident from other list
    other_incident_ids = [i for i in other_incident_ids if i != water_incident_id]

    # =========================================================================
    # EXIT CHECK
    # =========================================================================
    seed_ids_final = find_existing_seed_ids(supabase_client)
    if water_incident_id:
        verify_seed_results(supabase_client, water_incident_id, list(dict.fromkeys(other_incident_ids)), seed_ids_final)
    else:
        print("[WARN] No Ward 14 water incident detected. Check clustering results above.")

    print(f"\n[DONE] Phase 5 seeding complete.")
    print(f"Ward 14 water incident: {water_incident_id}")
    print(f"Total complaints seeded: {len(seed_ids_final)}")


if __name__ == "__main__":
    main()
