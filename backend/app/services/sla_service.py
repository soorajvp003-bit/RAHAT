import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, Optional, Tuple

logger = logging.getLogger("civicai.sla")

# Deterministic SLA threshold: 25% of SLA window remaining triggers APPROACHING_SLA
APPROACHING_THRESHOLD_RATIO = 0.25


def parse_datetime(dt_val: Any) -> Optional[datetime]:
    """Helper to parse ISO strings or datetime objects safely into UTC datetime."""
    if not dt_val:
        return None
    if isinstance(dt_val, datetime):
        if dt_val.tzinfo is None:
            return dt_val.replace(tzinfo=timezone.utc)
        return dt_val
    if isinstance(dt_val, str):
        try:
            return datetime.fromisoformat(dt_val.replace("Z", "+00:00"))
        except Exception:
            return None
    return None


def format_time_difference(seconds: float) -> str:
    """Formats seconds into human-readable duration."""
    abs_sec = abs(seconds)
    hours = int(abs_sec // 3600)
    minutes = int((abs_sec % 3600) // 60)

    if hours > 24:
        days = hours // 24
        rem_hours = hours % 24
        return f"{days}d {rem_hours}h"
    elif hours > 0:
        return f"{hours}h {minutes}m"
    else:
        return f"{minutes}m"


def compute_sla_state(complaint: Dict[str, Any], current_time: Optional[datetime] = None) -> Dict[str, Any]:
    """
    Computes real-time SLA state and countdown metrics for a complaint.
    
    Deterministic Rules:
    1. If status is RESOLVED or CLOSED:
       - Never escalated.
       - If resolved_at <= deadline: WITHIN_SLA
       - If resolved_at > deadline: RESOLVED_OVERDUE
    2. If active (not resolved):
       - If now > deadline (remaining_seconds <= 0):
         -> SLA_BREACHED (escalation_status = ESCALATED)
       - Else if remaining_seconds <= (total_sla_seconds * 0.25):
         -> APPROACHING_SLA (escalation_status = APPROACHING_SLA)
       - Else:
         -> WITHIN_SLA (escalation_status = WITHIN_SLA)
    """
    now = current_time or datetime.now(timezone.utc)
    
    created_at = parse_datetime(complaint.get("created_at")) or now
    sla_hours = complaint.get("sla_hours") or 48
    
    deadline = parse_datetime(complaint.get("deadline"))
    if not deadline:
        deadline = created_at + timedelta(hours=sla_hours)

    resolved_at = parse_datetime(complaint.get("resolved_at"))
    status = (complaint.get("status") or "SUBMITTED").upper()
    is_resolved = status in ("RESOLVED", "CLOSED")

    total_duration_seconds = max((deadline - created_at).total_seconds(), float(sla_hours * 3600), 3600.0)

    if is_resolved:
        if resolved_at and resolved_at > deadline:
            overdue_by = (resolved_at - deadline).total_seconds()
            return {
                "sla_state": "RESOLVED_OVERDUE",
                "escalation_status": "WITHIN_SLA",
                "is_escalated": False,
                "is_overdue": False,
                "time_remaining_seconds": 0.0,
                "time_remaining_formatted": f"Resolved (Late by {format_time_difference(overdue_by)})",
                "percentage_remaining": 0.0,
                "deadline": deadline.isoformat()
            }
        else:
            return {
                "sla_state": "RESOLVED_WITHIN_SLA",
                "escalation_status": "WITHIN_SLA",
                "is_escalated": False,
                "is_overdue": False,
                "time_remaining_seconds": 0.0,
                "time_remaining_formatted": "Resolved within SLA",
                "percentage_remaining": 100.0,
                "deadline": deadline.isoformat()
            }

    is_manually_escalated = (complaint.get("escalation_status") == "ESCALATED")

    # Active complaint calculation
    remaining_seconds = (deadline - now).total_seconds()
    pct_remaining = max(0.0, min(100.0, (remaining_seconds / total_duration_seconds) * 100.0))

    if remaining_seconds <= 0:
        overdue_sec = abs(remaining_seconds)
        return {
            "sla_state": "SLA_BREACHED",
            "escalation_status": "ESCALATED",
            "is_escalated": True,
            "is_overdue": True,
            "time_remaining_seconds": remaining_seconds,
            "time_remaining_formatted": f"Overdue by {format_time_difference(overdue_sec)}",
            "percentage_remaining": 0.0,
            "deadline": deadline.isoformat()
        }
    elif is_manually_escalated:
        return {
            "sla_state": "WITHIN_SLA" if remaining_seconds > (total_duration_seconds * APPROACHING_THRESHOLD_RATIO) else "APPROACHING_SLA",
            "escalation_status": "ESCALATED",
            "is_escalated": True,
            "is_overdue": False,
            "time_remaining_seconds": remaining_seconds,
            "time_remaining_formatted": f"{format_time_difference(remaining_seconds)} remaining (Escalated)",
            "percentage_remaining": round(pct_remaining, 1),
            "deadline": deadline.isoformat()
        }
    elif remaining_seconds <= (total_duration_seconds * APPROACHING_THRESHOLD_RATIO):
        return {
            "sla_state": "APPROACHING_SLA",
            "escalation_status": "APPROACHING_SLA",
            "is_escalated": False,
            "is_overdue": False,
            "time_remaining_seconds": remaining_seconds,
            "time_remaining_formatted": f"{format_time_difference(remaining_seconds)} remaining",
            "percentage_remaining": round(pct_remaining, 1),
            "deadline": deadline.isoformat()
        }
    else:
        return {
            "sla_state": "WITHIN_SLA",
            "escalation_status": "WITHIN_SLA",
            "is_escalated": False,
            "is_overdue": False,
            "time_remaining_seconds": remaining_seconds,
            "time_remaining_formatted": f"{format_time_difference(remaining_seconds)} remaining",
            "percentage_remaining": round(pct_remaining, 1),
            "deadline": deadline.isoformat()
        }


def evaluate_and_sync_complaint_sla(client, complaint: Dict[str, Any], current_time: Optional[datetime] = None) -> Dict[str, Any]:
    """
    Evaluates dynamic SLA state, auto-syncs database escalation_status if breached,
    and logs a timeline event if an active complaint has newly breached SLA.
    """
    sla_metrics = compute_sla_state(complaint, current_time)
    complaint_id = complaint["id"]
    current_db_status = complaint.get("escalation_status", "WITHIN_SLA")
    new_escalation_status = sla_metrics["escalation_status"]

    # If active complaint has breached deadline and DB escalation_status is not ESCALATED / SLA_BREACHED
    if sla_metrics["is_escalated"] and current_db_status not in ("ESCALATED", "SLA_BREACHED"):
        try:
            client.table("complaints").update({
                "escalation_status": "ESCALATED",
                "updated_at": datetime.now(timezone.utc).isoformat()
            }).eq("id", complaint_id).execute()

            # Check if timeline event already exists
            t_check = client.table("complaint_timeline")\
                .select("id")\
                .eq("complaint_id", complaint_id)\
                .eq("action", "COMPLAINT_ESCALATED")\
                .execute()

            if not t_check.data or len(t_check.data) == 0:
                timeline_entry = {
                    "complaint_id": complaint_id,
                    "action": "COMPLAINT_ESCALATED",
                    "description": f"SLA breached ({complaint.get('sla_hours', 48)}h deadline passed). Autonomous escalation triggered to department supervisory queue.",
                    "actor": "SLA_ENGINE"
                }
                client.table("complaint_timeline").insert(timeline_entry).execute()
                logger.info(f"Complaint {complaint_id[:8]} automatically escalated due to SLA breach.")
        except Exception as e:
            logger.error(f"Failed to persist auto-escalation for complaint {complaint_id}: {e}")

    # Attach computed SLA metrics to output
    complaint["escalation_status"] = new_escalation_status
    complaint["sla_metrics"] = sla_metrics
    return complaint


def escalate_complaint_explicit(client, complaint_id: str, reason: Optional[str] = None, actor: Optional[str] = None) -> Dict[str, Any]:
    """
    Executes explicit / manual officer escalation (POST /api/complaints/{id}/escalate).
    Validates complaint exists and is not already resolved.
    """
    comp_res = client.table("complaints").select("*").eq("id", complaint_id).execute()
    if not comp_res.data or len(comp_res.data) == 0:
        raise ValueError(f"Complaint with ID '{complaint_id}' not found.")
    
    complaint = comp_res.data[0]
    status = (complaint.get("status") or "").upper()
    if status in ("RESOLVED", "CLOSED"):
        raise ValueError("Cannot escalate a complaint that has already been resolved.")

    now = datetime.now(timezone.utc)
    client.table("complaints").update({
        "escalation_status": "ESCALATED",
        "updated_at": now.isoformat()
    }).eq("id", complaint_id).execute()

    actor_name = actor or "OFFICER"
    reason_txt = f" Escalation note: {reason.strip()}" if reason else " Manually escalated by municipal officer for immediate intervention."
    timeline_entry = {
        "complaint_id": complaint_id,
        "action": "COMPLAINT_ESCALATED",
        "description": f"Grievance escalated.{reason_txt}",
        "actor": actor_name
    }
    client.table("complaint_timeline").insert(timeline_entry).execute()

    # Fetch updated complaint with timeline
    updated_res = client.table("complaints").select("*").eq("id", complaint_id).execute()
    updated = updated_res.data[0]

    timeline_res = client.table("complaint_timeline")\
        .select("*")\
        .eq("complaint_id", complaint_id)\
        .order("created_at", desc=False)\
        .execute()

    updated["timeline"] = timeline_res.data or []
    return evaluate_and_sync_complaint_sla(client, updated, now)
