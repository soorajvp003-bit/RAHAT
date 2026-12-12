import re
import logging
from collections import Counter
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from app.services.similarity_service import (
    search_similar_complaints,
    MERGE_THRESHOLD,
    RELATED_THRESHOLD,
    STOPWORDS
)

logger = logging.getLogger("civicai.clustering")


def calculate_incident_trend(complaints: List[Dict[str, Any]]) -> float:
    """
    Calculates dynamic trend percentage from complaint timestamps.
    Divides the active cluster timeframe into earlier vs recent halves and calculates growth velocity.
    Formula: ((N_recent - N_prior) / max(N_prior, 1)) * 100.0
    """
    if not complaints or len(complaints) <= 1:
        return 0.0

    parsed_dates: List[datetime] = []
    for c in complaints:
        raw_dt = c.get("created_at")
        if isinstance(raw_dt, str):
            try:
                dt = datetime.fromisoformat(raw_dt.replace("Z", "+00:00"))
                parsed_dates.append(dt)
            except Exception:
                pass
        elif isinstance(raw_dt, datetime):
            parsed_dates.append(raw_dt)

    if len(parsed_dates) <= 1:
        return 0.0

    parsed_dates.sort()
    min_time = parsed_dates[0].timestamp()
    max_time = parsed_dates[-1].timestamp()
    mid_time = min_time + (max_time - min_time) / 2.0

    # If all complaints arrived at almost the exact same instant
    if max_time - min_time < 60:
        return round(float((len(parsed_dates) - 1) * 50.0), 2)

    prior_count = sum(1 for dt in parsed_dates if dt.timestamp() < mid_time)
    recent_count = sum(1 for dt in parsed_dates if dt.timestamp() >= mid_time)

    if prior_count == 0:
        trend = float(recent_count * 100.0)
    else:
        trend = ((recent_count - prior_count) / float(prior_count)) * 100.0

    return round(float(trend), 2)


def extract_cluster_evidence(complaints: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Extracts common keywords and evidence statements across all complaints in a cluster.
    """
    all_words: List[str] = []
    for c in complaints:
        text = c.get("complaint_text", "").lower()
        cleaned = re.sub(r"[^\w\s]", " ", text)
        words = [w for w in cleaned.split() if len(w) >= 3 and w not in STOPWORDS]
        all_words.extend(words)

    word_counts = Counter(all_words)
    top_keywords = [word for word, count in word_counts.most_common(6)]

    locations = list({c.get("location") for c in complaints if c.get("location")})
    primary_location = locations[0] if locations else "Multiple locations"

    return {
        "keywords": top_keywords,
        "primary_location": primary_location,
        "sample_quotes": [c.get("complaint_text", "")[:90] + "..." for c in complaints[:3]]
    }


def generate_ai_resolution_brief(
    department: str,
    location_ward: Optional[str],
    complaints: List[Dict[str, Any]],
    trend_pct: float
) -> Dict[str, Any]:
    """
    Generates an AI Resolution Brief synthesizing real evidence from all associated complaints.
    """
    evidence = extract_cluster_evidence(complaints)
    count = len(complaints)
    loc_str = location_ward or evidence["primary_location"]
    keywords_str = ", ".join(evidence["keywords"][:4]) if evidence["keywords"] else "civic disruption"

    if "water" in department.lower():
        action = f"Dispatch emergency pipeline inspection crew to {loc_str}. Check main feeder valve and arrange mobile water tankers."
        explanation = f"Localized water supply failure affecting {loc_str}. Cluster of {count} complaints indicates a major distribution main disruption."
    elif "lighting" in department.lower() or "electric" in department.lower():
        action = f"Deploy electrical maintenance team to inspect line feeders and replace faulty street light ballasts in {loc_str}."
        explanation = f"Concentrated lighting outage in {loc_str} posing safety risks. {count} reports confirm non-functional illumination."
    elif "road" in department.lower():
        action = f"Mobilize road repair squad for asphalt filling and pothole patchworks along {loc_str}."
        explanation = f"Road damage cluster with {count} grievance filings citing hazardous surface conditions and traffic bottlenecks."
    elif "drainage" in department.lower() or "sanitation" in department.lower():
        action = f"Deploy suction vehicle and sanitation crew to clear blockages and sanitize public areas in {loc_str}."
        explanation = f"Sanitation and drainage congestion cluster in {loc_str} with {count} reports of waterlogging or waste buildup."
    else:
        action = f"Assign municipal field inspector to {loc_str} for immediate on-site assessment and mitigation."
        explanation = f"Correlated {department} issues detected across {count} citizen filings in {loc_str}."

    return {
        "complaint_count": count,
        "trend_pct": trend_pct,
        "location": loc_str,
        "common_keywords": evidence["keywords"],
        "evidence_samples": evidence["sample_quotes"],
        "explanation": explanation,
        "recommended_action": action,
        "generated_at": datetime.now(timezone.utc).isoformat()
    }


def cluster_complaint_into_incident(
    client,
    complaint_id: str,
    complaint_text: str,
    embedding: Optional[List[float]],
    department: Optional[str],
    location: Optional[str],
    severity: int
) -> Dict[str, Any]:
    """
    Main clustering controller:
    - >= 0.85 -> Merges into best matching existing Incident
    - 0.70 - 0.85 -> Surfaces as related, does NOT auto-merge
    - < 0.70 -> Treats as unrelated, spawns new Incident
    """
    # 1. Search for existing similar complaints
    similar_matches = search_similar_complaints(
        client=client,
        target_complaint_id=complaint_id,
        target_text=complaint_text,
        target_embedding=embedding,
        department=department,
        limit=10
    )

    top_match = similar_matches[0] if similar_matches else None
    top_similarity = top_match["similarity"] if top_match else 0.0

    logger.info(f"Clustering complaint {complaint_id}: top similarity = {top_similarity} (Thresholds: Merge >= {MERGE_THRESHOLD}, Related >= {RELATED_THRESHOLD})")

    assigned_incident_id: Optional[str] = None
    cluster_action: str = "SPAWNED"

    # =========================================================================
    # Case 1: Threshold >= 0.85 (Likely Duplicate -> Attach to Incident)
    # =========================================================================
    if top_match and top_similarity >= MERGE_THRESHOLD:
        target_incident_id = top_match.get("incident_id")

        if not target_incident_id:
            # Matched complaint doesn't have an incident yet -> spawn one and attach both
            inc_title = f"{department or 'Civic'} Incident — {location or 'Ward Area'}"
            init_brief = generate_ai_resolution_brief(
                department=department or "General",
                location_ward=location,
                complaints=[
                    {"complaint_text": top_match["complaint_text"], "location": top_match.get("location"), "created_at": top_match.get("created_at")},
                    {"complaint_text": complaint_text, "location": location, "created_at": datetime.now(timezone.utc).isoformat()}
                ],
                trend_pct=50.0
            )

            new_inc_data = {
                "title": inc_title,
                "department": department or "General",
                "severity": max(severity, top_match.get("severity") or 5),
                "status": "OPEN",
                "complaint_count": 2,
                "first_seen": top_match.get("created_at") or datetime.now(timezone.utc).isoformat(),
                "last_seen": datetime.now(timezone.utc).isoformat(),
                "location_ward": location or top_match.get("location"),
                "ai_brief": init_brief,
                "trend_pct": 50.0
            }
            inc_res = client.table("incidents").insert(new_inc_data).execute()
            if inc_res.data:
                target_incident_id = str(inc_res.data[0]["id"])
                # Attach both complaints to new incident
                client.table("complaints").update({"incident_id": target_incident_id}).eq("id", top_match["id"]).execute()
        
        assigned_incident_id = target_incident_id
        cluster_action = "MERGED"

        # Attach new complaint to this Incident
        client.table("complaints").update({"incident_id": assigned_incident_id}).eq("id", complaint_id).execute()

        # Query all complaints currently in this incident to compute accurate count, trend, and brief
        all_comp_res = client.table("complaints").select("id, complaint_text, location, severity, created_at").eq("incident_id", assigned_incident_id).execute()
        all_complaints = all_comp_res.data or []

        comp_count = len(all_complaints)
        trend_pct = calculate_incident_trend(all_complaints)
        max_severity = max([c.get("severity") or 5 for c in all_complaints] + [severity])

        updated_brief = generate_ai_resolution_brief(
            department=department or "General",
            location_ward=location,
            complaints=all_complaints,
            trend_pct=trend_pct
        )

        # Update Incident aggregate stats
        client.table("incidents").update({
            "complaint_count": comp_count,
            "last_seen": datetime.now(timezone.utc).isoformat(),
            "severity": max_severity,
            "trend_pct": trend_pct,
            "ai_brief": updated_brief,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }).eq("id", assigned_incident_id).execute()

        # Log timeline entry
        client.table("complaint_timeline").insert({
            "complaint_id": complaint_id,
            "action": "ATTACHED_TO_INCIDENT",
            "description": f"Complaint attached to existing Incident '{assigned_incident_id}' (Similarity: {top_similarity * 100:.1f}% >= 85%). Incident complaint count is now {comp_count} (+{trend_pct:.1f}% trend).",
            "actor": "CIVICAI_CLUSTERING"
        }).execute()

    # =========================================================================
    # Case 2: 0.70 <= Threshold < 0.85 (Related -> Surface, DO NOT auto-merge)
    # Case 3: Threshold < 0.70 (Unrelated -> Spawn Incident)
    # =========================================================================
    else:
        cluster_action = "SPAWNED"
        inc_title = f"{department or 'Civic'} Issue — {location or 'Ward Area'}"
        single_complaint = [{"complaint_text": complaint_text, "location": location, "created_at": datetime.now(timezone.utc).isoformat()}]
        init_brief = generate_ai_resolution_brief(
            department=department or "General",
            location_ward=location,
            complaints=single_complaint,
            trend_pct=0.0
        )

        new_inc_data = {
            "title": inc_title,
            "department": department or "General",
            "severity": severity,
            "status": "OPEN",
            "complaint_count": 1,
            "first_seen": datetime.now(timezone.utc).isoformat(),
            "last_seen": datetime.now(timezone.utc).isoformat(),
            "location_ward": location,
            "ai_brief": init_brief,
            "trend_pct": 0.0
        }
        inc_res = client.table("incidents").insert(new_inc_data).execute()
        if inc_res.data:
            assigned_incident_id = str(inc_res.data[0]["id"])
            client.table("complaints").update({"incident_id": assigned_incident_id}).eq("id", complaint_id).execute()

        # Log timeline events
        if top_match and top_similarity >= RELATED_THRESHOLD:
            # Related but not merged
            client.table("complaint_timeline").insert({
                "complaint_id": complaint_id,
                "action": "RELATED_COMPLAINTS_DETECTED",
                "description": f"Identified related complaint '{top_match['id']}' with {top_similarity * 100:.1f}% similarity (between 70%-85%). Retained as distinct incident for human triage.",
                "actor": "CIVICAI_CLUSTERING"
            }).execute()
        else:
            client.table("complaint_timeline").insert({
                "complaint_id": complaint_id,
                "action": "INCIDENT_SPAWNED",
                "description": f"Registered new distinct Incident cluster '{assigned_incident_id}'.",
                "actor": "CIVICAI_CLUSTERING"
            }).execute()

    return {
        "incident_id": assigned_incident_id,
        "action": cluster_action,
        "top_similarity": top_similarity,
        "related_matches": similar_matches[:5]
    }
