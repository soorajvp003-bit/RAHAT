from typing import Optional, List
from fastapi import APIRouter, HTTPException, Query, status
from app.core.supabase import get_supabase_client
from app.schemas.dashboard import (
    DashboardStatsResponse,
    DepartmentResponse,
    OfficerResponse
)

router = APIRouter(prefix="/api", tags=["Dashboard"])


from app.services.sla_service import compute_sla_state


@router.get("/dashboard/stats", response_model=DashboardStatsResponse)
def get_dashboard_stats():
    """
    Returns real-time grievance statistics, active incidents, and breakdown counts.
    """
    client = get_supabase_client()
    if not client:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service is currently unavailable."
        )

    try:
        # Fetch complaints
        comp_res = client.table("complaints").select("id, status, priority, escalation_status, created_at, deadline, sla_hours, resolved_at").execute()
        complaints = comp_res.data or []

        total_complaints = len(complaints)
        pending = sum(1 for c in complaints if c.get("status") in ("SUBMITTED", "ANALYZED", "ASSIGNED"))
        in_progress = sum(1 for c in complaints if c.get("status") == "IN_PROGRESS")
        resolved = sum(1 for c in complaints if c.get("status") in ("RESOLVED", "CLOSED"))
        high_priority = sum(1 for c in complaints if c.get("priority") == "HIGH")
        critical = sum(1 for c in complaints if c.get("priority") == "CRITICAL")
        
        # Calculate dynamic escalated count: active complaints where deadline has passed or escalation_status is set
        escalated = 0
        for c in complaints:
            metrics = compute_sla_state(c)
            if metrics["is_escalated"] or c.get("escalation_status") in ("ESCALATED", "SLA_BREACHED"):
                escalated += 1

        # Fetch incidents
        inc_res = client.table("incidents").select("id, status").execute()
        incidents = inc_res.data or []
        total_incidents = len(incidents)
        active_incidents = sum(1 for inc in incidents if inc.get("status") not in ("RESOLVED", "CLOSED"))

        # Fetch departments and officers count
        dept_res = client.table("departments").select("id", count="exact").execute()
        off_res = client.table("officers").select("id", count="exact").execute()

        return {
            "total_complaints": total_complaints,
            "pending": pending,
            "in_progress": in_progress,
            "resolved": resolved,
            "high_priority": high_priority,
            "critical": critical,
            "escalated": escalated,
            "total_incidents": total_incidents,
            "active_incidents": active_incidents,
            "departments_count": dept_res.count or 8,
            "officers_count": off_res.count or 6
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to aggregate dashboard statistics: {str(e)}"
        )


@router.get("/departments", response_model=List[DepartmentResponse])
def list_departments():
    """
    Lists all civic departments.
    """
    client = get_supabase_client()
    if not client:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service is currently unavailable."
        )

    res = client.table("departments").select("*").order("name", desc=False).execute()
    return res.data or []


@router.get("/officers", response_model=List[OfficerResponse])
def list_officers(department: Optional[str] = Query(None)):
    """
    Lists officers, optionally filtered by department.
    """
    client = get_supabase_client()
    if not client:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service is currently unavailable."
        )

    query = client.table("officers").select("*")
    if department:
        query = query.eq("department", department)
    res = query.order("name", desc=False).execute()
    return res.data or []
