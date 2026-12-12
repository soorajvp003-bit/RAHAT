from typing import Optional, List, Dict, Any
from fastapi import APIRouter, HTTPException, Query, status
from app.core.supabase import get_supabase_client
from app.schemas.incident import (
    IncidentResponse,
    IncidentDetailResponse,
    IncidentListResponse
)
from app.services.sla_service import evaluate_and_sync_complaint_sla
from app.services.incident_intelligence_service import compute_incident_intelligence

router = APIRouter(prefix="/api/incidents", tags=["Incidents"])


@router.get("", response_model=IncidentListResponse)
def list_incidents(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    department: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    sort_by: Optional[str] = Query(None)
):
    """
    List all incident clusters with filtering, pagination, and dynamic incident intelligence scoring.
    Supports sort_by=urgency to order clusters by descending urgency score.
    """
    client = get_supabase_client()
    if not client:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service is currently unavailable."
        )

    try:
        query = client.table("incidents").select("*", count="exact")
        if department:
            query = query.eq("department", department)
        if status_filter:
            query = query.eq("status", status_filter)

        query = query.order("last_seen", desc=True).range(offset, offset + limit - 1)
        res = query.execute()

        raw_incidents: List[Dict[str, Any]] = res.data or []
        if not raw_incidents:
            return {"total": 0, "incidents": []}

        # Query complaints for these incidents to compute live SLA & emerging factors
        incident_ids = [inc["id"] for inc in raw_incidents if inc.get("id")]
        complaints_by_incident: Dict[str, List[Dict[str, Any]]] = {inc_id: [] for inc_id in incident_ids}

        if incident_ids:
            try:
                comp_res = client.table("complaints")\
                    .select("id, incident_id, status, escalation_status, created_at, deadline, sla_hours, resolved_at")\
                    .in_("incident_id", incident_ids)\
                    .execute()
                for c in (comp_res.data or []):
                    i_id = c.get("incident_id")
                    if i_id and i_id in complaints_by_incident:
                        complaints_by_incident[i_id].append(c)
            except Exception:
                pass

        # Compute Incident Intelligence dynamically for each incident
        enriched_incidents = []
        for inc in raw_incidents:
            inc_comps = complaints_by_incident.get(inc.get("id"), [])
            intel = compute_incident_intelligence(inc, complaints=inc_comps)
            
            inc["urgency_score"] = intel["urgency_score"]
            inc["urgency_level"] = intel["urgency_level"]
            inc["why_urgent"] = intel["why_urgent"]
            inc["factors"] = intel["factors"]
            inc["emerging"] = intel["emerging"]
            inc["emerging_reason"] = intel["emerging_reason"]
            inc["intelligence"] = intel
            enriched_incidents.append(inc)

        # Support sorting by urgency score descending
        if sort_by == "urgency":
            enriched_incidents.sort(key=lambda x: (x.get("urgency_score") or 0), reverse=True)

        return {
            "total": res.count or len(enriched_incidents),
            "incidents": enriched_incidents
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error while listing incidents: {str(e)}"
        )


@router.get("/{incident_id}", response_model=IncidentDetailResponse)
def get_incident(incident_id: str):
    """
    Fetch an Incident cluster by ID including its dynamic Incident Intelligence,
    AI Resolution Brief, and associated complaints with evaluated SLA metrics.
    """
    client = get_supabase_client()
    if not client:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service is currently unavailable."
        )

    try:
        # 1. Fetch incident record
        inc_res = client.table("incidents").select("*").eq("id", incident_id).execute()
        if not inc_res.data or len(inc_res.data) == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Incident with ID '{incident_id}' not found."
            )
        
        incident_data = inc_res.data[0]

        # 2. Fetch associated complaints
        comp_res = client.table("complaints")\
            .select("*")\
            .eq("incident_id", incident_id)\
            .order("created_at", desc=False)\
            .execute()

        raw_complaints = comp_res.data or []
        synced_complaints = [evaluate_and_sync_complaint_sla(client, c) for c in raw_complaints]
        incident_data["complaints"] = synced_complaints

        # 3. Compute live Incident Intelligence
        intel = compute_incident_intelligence(incident_data, complaints=synced_complaints)
        incident_data["urgency_score"] = intel["urgency_score"]
        incident_data["urgency_level"] = intel["urgency_level"]
        incident_data["why_urgent"] = intel["why_urgent"]
        incident_data["factors"] = intel["factors"]
        incident_data["emerging"] = intel["emerging"]
        incident_data["emerging_reason"] = intel["emerging_reason"]
        incident_data["intelligence"] = intel

        return incident_data

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error while querying incident: {str(e)}"
        )
