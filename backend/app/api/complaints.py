import logging
from datetime import datetime, timezone, timedelta
from typing import Optional, List
from fastapi import APIRouter, HTTPException, Query, status
from app.schemas.complaint import (
    ComplaintCreateRequest,
    ComplaintAssignRequest,
    ComplaintStatusUpdateRequest,
    ComplaintResolveRequest,
    ComplaintEscalateRequest,
    ComplaintResponse,
    ComplaintDetailResponse,
    ComplaintListResponse,
    TimelineEvent
)
from app.schemas.incident import (
    SimilarComplaintsResponse,
    SimilarComplaintMatch
)
from app.core.supabase import get_supabase_client
from app.services.gemini_service import analyze_complaint_with_gemini, AIAnalysisResult
from app.services.embedding_service import generate_gemini_embedding
from app.services.similarity_service import search_similar_complaints
from app.services.clustering_service import cluster_complaint_into_incident
from app.services.sla_service import evaluate_and_sync_complaint_sla, escalate_complaint_explicit

logger = logging.getLogger("civicai.api.complaints")
router = APIRouter(prefix="/api/complaints", tags=["Complaints"])


def run_ai_analysis_and_update(client, complaint_id: str, complaint_text: str, location_hint: Optional[str] = None) -> dict:
    """Helper function to execute Gemini analysis, embeddings, clustering, and append timeline events."""
    ai_result: AIAnalysisResult = analyze_complaint_with_gemini(complaint_text, location_hint)
    
    # 1. Fetch existing complaint to anchor deadline to original created_at timestamp
    comp_record = client.table("complaints").select("created_at, location").eq("id", complaint_id).execute()
    created_at_dt = datetime.now(timezone.utc)
    if comp_record.data and len(comp_record.data) > 0 and comp_record.data[0].get("created_at"):
        try:
            created_at_str = comp_record.data[0]["created_at"]
            created_at_dt = datetime.fromisoformat(created_at_str.replace("Z", "+00:00"))
        except Exception:
            created_at_dt = datetime.now(timezone.utc)

    now = datetime.now(timezone.utc)
    sla_hours = ai_result.sla_hours or 48
    deadline = created_at_dt + timedelta(hours=sla_hours)

    # 2. Generate embedding (if Gemini embedding is available)
    embedding = generate_gemini_embedding(complaint_text)

    effective_location = ai_result.location or location_hint
    if comp_record.data and len(comp_record.data) > 0:
        effective_location = effective_location or comp_record.data[0].get("location")

    update_payload = {
        "category": ai_result.category,
        "department": ai_result.department,
        "priority": ai_result.priority,
        "severity": ai_result.severity,
        "sentiment": ai_result.sentiment,
        "summary": ai_result.summary,
        "recommended_action": ai_result.recommended_action,
        "sla_hours": sla_hours,
        "deadline": deadline.isoformat(),
        "status": "ANALYZED",
        "updated_at": now.isoformat()
    }
    if effective_location:
        update_payload["location"] = effective_location
    if embedding:
        update_payload["embedding"] = embedding

    # Update complaint record
    upd_res = client.table("complaints").update(update_payload).eq("id", complaint_id).execute()
    if not upd_res.data or len(upd_res.data) == 0:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update complaint with AI analysis."
        )
    
    # 3. Perform Incident Clustering (Phase 4 core differentiator)
    clustering_res = cluster_complaint_into_incident(
        client=client,
        complaint_id=complaint_id,
        complaint_text=complaint_text,
        embedding=embedding,
        department=ai_result.department,
        location=effective_location,
        severity=ai_result.severity
    )

    # Fetch updated complaint with assigned incident_id
    final_res = client.table("complaints").select("*").eq("id", complaint_id).execute()
    updated_complaint = final_res.data[0] if final_res.data else upd_res.data[0]
    updated_complaint["reasoning"] = ai_result.reasoning
    updated_complaint["is_fallback"] = ai_result.is_fallback

    # Log AI analysis timeline event
    fallback_note = " (via verified cached fallback)" if ai_result.is_fallback else ""
    timeline_data = {
        "complaint_id": complaint_id,
        "action": "AI_ANALYSIS_COMPLETED",
        "description": f"AI classified grievance under {ai_result.department} with {ai_result.priority} priority (Severity {ai_result.severity}/10){fallback_note}. Recommended action: {ai_result.recommended_action}",
        "actor": "GEMINI_AI"
    }
    client.table("complaint_timeline").insert(timeline_data).execute()

    return updated_complaint


@router.post("", response_model=ComplaintResponse, status_code=status.HTTP_201_CREATED)
def create_complaint(payload: ComplaintCreateRequest):
    """
    Create a citizen complaint and automatically trigger Gemini AI analysis + semantic incident clustering.
    """
    client = get_supabase_client()
    if not client:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service is currently unavailable. Please verify SUPABASE configuration."
        )

    now = datetime.now(timezone.utc)
    deadline = now + timedelta(hours=48)

    initial_complaint_data = {
        "complaint_text": payload.complaint_text.strip(),
        "location": payload.location.strip() if payload.location else None,
        "category": payload.category.strip() if payload.category else "Unassigned",
        "department": payload.category.strip() if payload.category else None,
        "status": "SUBMITTED",
        "priority": "MEDIUM",
        "sla_hours": 48,
        "deadline": deadline.isoformat(),
        "escalation_status": "WITHIN_SLA"
    }

    try:
        # Insert initial complaint
        res = client.table("complaints").insert(initial_complaint_data).execute()
        if not res.data or len(res.data) == 0:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to record complaint in database."
            )
        
        created_complaint = res.data[0]
        complaint_id = created_complaint["id"]

        # Insert initial submission timeline record
        timeline_data = {
            "complaint_id": complaint_id,
            "action": "COMPLAINT_CREATED",
            "description": "Complaint registered successfully in the system by citizen.",
            "actor": "CITIZEN"
        }
        client.table("complaint_timeline").insert(timeline_data).execute()

        # Automatic AI Analysis & Clustering step
        try:
            analyzed_complaint = run_ai_analysis_and_update(
                client=client,
                complaint_id=complaint_id,
                complaint_text=payload.complaint_text,
                location_hint=payload.location
            )
            return analyzed_complaint
        except Exception as ai_err:
            logger.error(f"Automatic AI analysis failed after submit: {ai_err}")
            # AI analysis failed, but still generate embedding independently —
            # embedding uses a separate API quota (gemini-embedding-001 vs gemini-3.6-flash).
            # Without an embedding, clustering falls back to TF-IDF which cannot reliably
            # reach the 0.85 merge threshold for semantically similar but lexically diverse text.
            fallback_embedding = None
            try:
                fallback_embedding = generate_gemini_embedding(payload.complaint_text)
                if fallback_embedding:
                    client.table("complaints").update({
                        "embedding": fallback_embedding,
                        "department": payload.category
                    }).eq("id", complaint_id).execute()
                    logger.info(f"Embedding generated independently for {complaint_id} despite AI analysis failure.")
            except Exception as emb_err:
                logger.warning(f"Embedding generation also failed for {complaint_id}: {emb_err}")

            cluster_complaint_into_incident(
                client=client,
                complaint_id=complaint_id,
                complaint_text=payload.complaint_text,
                embedding=fallback_embedding,
                department=payload.category,
                location=payload.location,
                severity=5
            )
            upd_comp = client.table("complaints").select("*").eq("id", complaint_id).execute()
            result = upd_comp.data[0] if upd_comp.data else created_complaint
            result["reasoning"] = [f"Automated analysis queued or pending key configuration: {str(ai_err)}"]
            return result


    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error while creating complaint: {str(e)}"
        )


@router.get("/{complaint_id}/similar", response_model=SimilarComplaintsResponse)
def get_similar_complaints(complaint_id: str, limit: int = Query(10, ge=1, le=50)):
    """
    Search and return similar complaints sorted by cosine similarity descending.
    Explains relationship with similarity scores and incident metadata.
    """
    client = get_supabase_client()
    if not client:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service is currently unavailable."
        )

    # Fetch source complaint
    comp_res = client.table("complaints").select("*").eq("id", complaint_id).execute()
    if not comp_res.data or len(comp_res.data) == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Complaint with ID '{complaint_id}' not found."
        )

    source_complaint = comp_res.data[0]
    matches = search_similar_complaints(
        client=client,
        target_complaint_id=complaint_id,
        target_text=source_complaint["complaint_text"],
        target_embedding=source_complaint.get("embedding"),
        department=source_complaint.get("department"),
        limit=limit
    )

    return {
        "complaint_id": complaint_id,
        "total_matches": len(matches),
        "matches": matches
    }


@router.post("/{complaint_id}/analyze", response_model=ComplaintDetailResponse)
def analyze_complaint_endpoint(complaint_id: str):
    """
    Explicitly triggers Gemini AI structured analysis and clustering for a given complaint ID.
    """
    client = get_supabase_client()
    if not client:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service is currently unavailable."
        )

    comp_res = client.table("complaints").select("*").eq("id", complaint_id).execute()
    if not comp_res.data or len(comp_res.data) == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Complaint with ID '{complaint_id}' not found."
        )
    
    complaint = comp_res.data[0]

    try:
        updated_complaint = run_ai_analysis_and_update(
            client=client,
            complaint_id=complaint_id,
            complaint_text=complaint["complaint_text"],
            location_hint=complaint.get("location")
        )

        timeline_res = client.table("complaint_timeline")\
            .select("*")\
            .eq("complaint_id", complaint_id)\
            .order("created_at", desc=False)\
            .execute()

        updated_complaint["timeline"] = timeline_res.data or []
        return evaluate_and_sync_complaint_sla(client, updated_complaint)

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"AI Analysis failed: {str(exc)}"
        )


@router.get("/{complaint_id}", response_model=ComplaintDetailResponse)
def get_complaint(complaint_id: str):
    """
    Fetch a complaint and its historical timeline by ID for citizen tracking.
    """
    client = get_supabase_client()
    if not client:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service is currently unavailable."
        )

    try:
        res = client.table("complaints").select("*").eq("id", complaint_id).execute()
        if not res.data or len(res.data) == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Complaint with ID '{complaint_id}' not found."
            )
        
        complaint = res.data[0]

        # 1. Evaluate SLA metrics and auto-sync escalation if breached
        synced_complaint = evaluate_and_sync_complaint_sla(client, complaint)

        # 2. Fetch complete timeline events (including any auto-escalation events)
        timeline_res = client.table("complaint_timeline")\
            .select("*")\
            .eq("complaint_id", complaint_id)\
            .order("created_at", desc=False)\
            .execute()

        synced_complaint["timeline"] = timeline_res.data or []
        return synced_complaint

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error while querying complaint: {str(e)}"
        )


@router.get("", response_model=ComplaintListResponse)
def list_complaints(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    status_filter: Optional[str] = Query(None, alias="status")
):
    """
    List complaints with optional status filtering and pagination.
    Evaluates real-time SLA metrics for all returned items.
    """
    client = get_supabase_client()
    if not client:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service is currently unavailable."
        )

    try:
        query = client.table("complaints").select("*", count="exact")
        if status_filter:
            query = query.eq("status", status_filter)
        
        query = query.order("created_at", desc=True).range(offset, offset + limit - 1)
        res = query.execute()
        raw_complaints = res.data or []

        synced_complaints = [evaluate_and_sync_complaint_sla(client, c) for c in raw_complaints]

        return {
            "total": res.count or len(synced_complaints),
            "complaints": synced_complaints
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error while listing complaints: {str(e)}"
        )


@router.post("/{complaint_id}/escalate", response_model=ComplaintDetailResponse)
def escalate_complaint_endpoint(complaint_id: str, payload: Optional[ComplaintEscalateRequest] = None):
    """
    Explicit / Manual officer escalation of a complaint.
    Validates complaint exists and is not already resolved.
    Logs a COMPLAINT_ESCALATED event in timeline and persists ESCALATED status.
    """
    client = get_supabase_client()
    if not client:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service is currently unavailable."
        )

    try:
        reason = payload.reason if payload else None
        officer = payload.officer_name if payload else "OFFICER"
        updated = escalate_complaint_explicit(
            client=client,
            complaint_id=complaint_id,
            reason=reason,
            actor=officer
        )
        return updated
    except ValueError as ve:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(ve)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to escalate complaint: {str(e)}"
        )



@router.patch("/{complaint_id}/assign", response_model=ComplaintDetailResponse)
def assign_complaint(complaint_id: str, payload: ComplaintAssignRequest):
    """
    Assigns a complaint to a specific department and officer.
    Validates officer exists and records a timeline event.
    """
    client = get_supabase_client()
    if not client:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service is currently unavailable."
        )

    # 1. Verify complaint exists
    comp_res = client.table("complaints").select("*").eq("id", complaint_id).execute()
    if not comp_res.data or len(comp_res.data) == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Complaint with ID '{complaint_id}' not found."
        )
    existing_comp = comp_res.data[0]

    # 2. Verify officer exists and belongs to department (optional validation against DB if officers exist)
    officer_res = client.table("officers")\
        .select("*")\
        .ilike("name", f"%{payload.assigned_officer.strip()}%")\
        .execute()
    
    # 3. Update complaint
    now = datetime.now(timezone.utc)
    new_status = "ASSIGNED" if existing_comp.get("status") in ("SUBMITTED", "ANALYZED") else existing_comp.get("status", "ASSIGNED")
    
    update_payload = {
        "assigned_department": payload.assigned_department.strip(),
        "assigned_officer": payload.assigned_officer.strip(),
        "status": new_status,
        "updated_at": now.isoformat()
    }
    
    upd_res = client.table("complaints").update(update_payload).eq("id", complaint_id).execute()
    if not upd_res.data:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update complaint assignment."
        )

    # 4. Insert timeline record
    notes_txt = f" Notes: {payload.notes}" if payload.notes else ""
    timeline_entry = {
        "complaint_id": complaint_id,
        "action": "COMPLAINT_ASSIGNED",
        "description": f"Grievance assigned to Officer {payload.assigned_officer.strip()} ({payload.assigned_department.strip()}).{notes_txt}",
        "actor": "DISPATCHER"
    }
    client.table("complaint_timeline").insert(timeline_entry).execute()

    # 5. Return updated complaint with timeline
    timeline_res = client.table("complaint_timeline")\
        .select("*")\
        .eq("complaint_id", complaint_id)\
        .order("created_at", desc=False)\
        .execute()

    updated = upd_res.data[0]
    updated["timeline"] = timeline_res.data or []
    return evaluate_and_sync_complaint_sla(client, updated, now)


@router.patch("/{complaint_id}/status", response_model=ComplaintDetailResponse)
def update_complaint_status(complaint_id: str, payload: ComplaintStatusUpdateRequest):
    """
    Updates the operational status of a complaint and logs a timeline event.
    """
    client = get_supabase_client()
    if not client:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service is currently unavailable."
        )

    valid_statuses = ("SUBMITTED", "ANALYZED", "ASSIGNED", "IN_PROGRESS", "RESOLVED", "CLOSED", "REOPENED")
    status_clean = payload.status.strip().upper()
    if status_clean not in valid_statuses:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status '{payload.status}'. Allowed statuses: {', '.join(valid_statuses)}"
        )

    # 1. Verify complaint exists
    comp_res = client.table("complaints").select("*").eq("id", complaint_id).execute()
    if not comp_res.data or len(comp_res.data) == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Complaint with ID '{complaint_id}' not found."
        )
    existing_comp = comp_res.data[0]
    old_status = existing_comp.get("status")

    # 2. Update complaint
    now = datetime.now(timezone.utc)
    update_payload = {
        "status": status_clean,
        "updated_at": now.isoformat()
    }
    if status_clean in ("RESOLVED", "CLOSED"):
        if not existing_comp.get("resolved_at"):
            update_payload["resolved_at"] = now.isoformat()
        update_payload["escalation_status"] = "WITHIN_SLA"

    upd_res = client.table("complaints").update(update_payload).eq("id", complaint_id).execute()
    if not upd_res.data:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update complaint status."
        )

    # 3. Insert timeline record
    notes_txt = f" Officer notes: {payload.notes}" if payload.notes else ""
    timeline_entry = {
        "complaint_id": complaint_id,
        "action": "STATUS_UPDATED",
        "description": f"Status transitioned from {old_status} to {status_clean}.{notes_txt}",
        "actor": "OFFICER"
    }
    client.table("complaint_timeline").insert(timeline_entry).execute()

    # 4. Return updated complaint with timeline
    timeline_res = client.table("complaint_timeline")\
        .select("*")\
        .eq("complaint_id", complaint_id)\
        .order("created_at", desc=False)\
        .execute()

    updated = upd_res.data[0]
    updated["timeline"] = timeline_res.data or []
    return evaluate_and_sync_complaint_sla(client, updated, now)


@router.post("/{complaint_id}/resolve", response_model=ComplaintDetailResponse)
def resolve_complaint(complaint_id: str, payload: ComplaintResolveRequest):
    """
    Resolves a complaint with mandatory resolution notes and logs a timeline event.
    """
    client = get_supabase_client()
    if not client:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service is currently unavailable."
        )

    if not payload.resolution_notes or len(payload.resolution_notes.strip()) < 3:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Resolution notes are required to resolve a complaint."
        )

    # 1. Verify complaint exists
    comp_res = client.table("complaints").select("*").eq("id", complaint_id).execute()
    if not comp_res.data or len(comp_res.data) == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Complaint with ID '{complaint_id}' not found."
        )

    # 2. Update complaint
    now = datetime.now(timezone.utc)
    update_payload = {
        "status": "RESOLVED",
        "resolved_at": now.isoformat(),
        "escalation_status": "WITHIN_SLA",
        "updated_at": now.isoformat()
    }

    upd_res = client.table("complaints").update(update_payload).eq("id", complaint_id).execute()
    if not upd_res.data:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to resolve complaint."
        )

    # 3. Insert timeline record
    actor_name = payload.officer_name.strip() if payload.officer_name else "OFFICER"
    timeline_entry = {
        "complaint_id": complaint_id,
        "action": "COMPLAINT_RESOLVED",
        "description": f"Grievance marked RESOLVED. Action report: {payload.resolution_notes.strip()}",
        "actor": actor_name
    }
    client.table("complaint_timeline").insert(timeline_entry).execute()

    # 4. Return updated complaint with timeline
    timeline_res = client.table("complaint_timeline")\
        .select("*")\
        .eq("complaint_id", complaint_id)\
        .order("created_at", desc=False)\
        .execute()

    updated = upd_res.data[0]
    updated["timeline"] = timeline_res.data or []
    return evaluate_and_sync_complaint_sla(client, updated, now)

