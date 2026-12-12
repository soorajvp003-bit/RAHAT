import math
import logging
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional, Tuple
from app.services.sla_service import compute_sla_state, parse_datetime

logger = logging.getLogger("civicai.intelligence")

# Weight constants totaling 100 points
WEIGHT_SEVERITY = 40
WEIGHT_IMPACT = 25
WEIGHT_TREND = 15
WEIGHT_SLA = 20


def calculate_severity_score(severity: int) -> int:
    """
    Severity factor: 0 - 40 points.
    Formula: round(severity / 10 * 40)
    """
    clamped_sev = max(1, min(10, severity or 5))
    return int(round((clamped_sev / 10.0) * WEIGHT_SEVERITY))


def calculate_impact_score(complaint_count: int) -> int:
    """
    Citizen Report Impact factor: 0 - 25 points.
    Logarithmic saturation curve: min(25, round(25 * ln(1 + count) / ln(21)))
    """
    count = max(0, complaint_count or 0)
    if count <= 0:
        return 0
    
    score = round(WEIGHT_IMPACT * (math.log(1.0 + count) / math.log(21.0)))
    return int(min(WEIGHT_IMPACT, max(0, score)))


def calculate_trend_score(trend_pct: float) -> int:
    """
    Growth / Trend factor: 0 - 15 points.
    Piecewise mapping:
      <= 0%   -> 0
      0 - 25% -> 5
      > 25 - 50% -> 10
      > 50%   -> 15
    """
    trend = float(trend_pct or 0.0)
    if trend <= 0.0:
        return 0
    elif trend <= 25.0:
        return 5
    elif trend <= 50.0:
        return 10
    else:
        return 15


def calculate_sla_score(complaints: List[Dict[str, Any]], current_time: Optional[datetime] = None) -> int:
    """
    SLA risk factor: 0 - 20 points.
    Evaluates live SLA state across active complaints.
      - breached / escalated = weight 1.0
      - approaching SLA      = weight 0.5
      - within SLA           = weight 0.0
    Resolved complaints contribute 0 SLA risk.
    """
    if not complaints:
        return 0

    now = current_time or datetime.now(timezone.utc)
    active_complaints = []
    
    for c in complaints:
        status = (c.get("status") or "SUBMITTED").upper()
        if status not in ("RESOLVED", "CLOSED"):
            active_complaints.append(c)

    if not active_complaints:
        return 0

    total_risk_weight = 0.0
    for c in active_complaints:
        sla_data = c.get("sla_metrics")
        if not sla_data:
            sla_data = compute_sla_state(c, current_time=now)
        
        sla_state = sla_data.get("sla_state") or "WITHIN_SLA"
        is_escalated = sla_data.get("is_escalated") or (c.get("escalation_status") == "ESCALATED")
        is_overdue = sla_data.get("is_overdue") or (sla_state == "SLA_BREACHED")

        if is_overdue or is_escalated:
            total_risk_weight += 1.0
        elif sla_state == "APPROACHING_SLA":
            total_risk_weight += 0.5
        else:
            total_risk_weight += 0.0

    risk_ratio = total_risk_weight / float(len(active_complaints))
    score = round(risk_ratio * WEIGHT_SLA)
    return int(min(WEIGHT_SLA, max(0, score)))


def determine_urgency_level(score: int) -> str:
    """Maps 0-100 score to Urgency Level."""
    if score >= 80:
        return "CRITICAL"
    elif score >= 60:
        return "HIGH"
    elif score >= 40:
        return "MODERATE"
    else:
        return "LOW"


def generate_why_urgent_explanation(
    urgency_level: str,
    sev_score: int,
    impact_score: int,
    trend_score: int,
    sla_score: int,
    complaint_count: int,
    trend_pct: float,
    emerging: bool
) -> str:
    """Generates human-readable explanation of why the incident has its urgency rating."""
    drivers = []
    
    if sev_score >= 32:
        drivers.append("critical severity")
    elif sev_score >= 24:
        drivers.append("high severity")

    if impact_score >= 20:
        drivers.append(f"high citizen report impact ({complaint_count} complaints)")
    elif impact_score >= 12:
        drivers.append(f"moderate citizen report volume ({complaint_count} complaints)")

    if trend_score >= 15:
        drivers.append(f"rapid surge (+{trend_pct:.1f}% growth)")
    elif trend_score >= 10:
        drivers.append(f"steady increase (+{trend_pct:.1f}% growth)")

    if sla_score >= 15:
        drivers.append("critical SLA breach / escalation risk")
    elif sla_score >= 8:
        drivers.append("approaching SLA deadline pressure")

    if not drivers:
        if urgency_level == "LOW":
            return "Standard municipal priority with minimal SLA risk and stable complaint volume."
        return f"{urgency_level.capitalize()} priority based on initial assessment."

    summary = ", ".join(drivers)
    # Capitalize first letter
    summary = summary[0].upper() + summary[1:]
    
    if emerging:
        return f"{summary}, with active emerging influx signals."
    return f"{summary}."


def detect_emerging_incident(
    first_seen: Optional[Any],
    last_seen: Optional[Any],
    complaint_count: int,
    trend_pct: float,
    complaints: List[Dict[str, Any]],
    current_time: Optional[datetime] = None
) -> Tuple[bool, Optional[str]]:
    """
    Deterministic Emerging Incident Detection:
    E1 - Rapid Burst:
         >= 3 complaints within a 4-hour window OR >= 5 complaints within a 12-hour window.
    E2 - Fast-growing Young Incident:
         Incident age < 48 hours AND complaint_count >= 3 AND trend_pct >= 50%.
    """
    now = current_time or datetime.now(timezone.utc)
    
    # Parse complaint timestamps
    parsed_timestamps: List[datetime] = []
    for c in complaints:
        dt = parse_datetime(c.get("created_at"))
        if dt:
            parsed_timestamps.append(dt)

    # Sort chronologically
    parsed_timestamps.sort()
    effective_count = max(complaint_count, len(parsed_timestamps))

    # --- Rule E1: Rapid Burst Window Detection ---
    # Check sliding window for >= 3 complaints in 4h (14400s) and >= 5 complaints in 12h (43200s)
    if len(parsed_timestamps) >= 3:
        # Check 4-hour window
        for i in range(len(parsed_timestamps) - 2):
            w_start = parsed_timestamps[i]
            w_end = parsed_timestamps[i + 2]
            span_seconds = (w_end - w_start).total_seconds()
            if span_seconds <= 14400:  # 4 hours
                # Count total within 4h from w_start
                count_in_window = sum(1 for t in parsed_timestamps if 0 <= (t - w_start).total_seconds() <= 14400)
                window_hrs = max(1, round(span_seconds / 3600))
                return True, f"Rapid influx: {count_in_window} related complaints filed within {window_hrs} hours."

    if len(parsed_timestamps) >= 5:
        # Check 12-hour window
        for i in range(len(parsed_timestamps) - 4):
            w_start = parsed_timestamps[i]
            w_end = parsed_timestamps[i + 4]
            span_seconds = (w_end - w_start).total_seconds()
            if span_seconds <= 43200:  # 12 hours
                count_in_window = sum(1 for t in parsed_timestamps if 0 <= (t - w_start).total_seconds() <= 43200)
                window_hrs = max(1, round(span_seconds / 3600))
                return True, f"Rapid influx: {count_in_window} related complaints filed within {window_hrs} hours."

    # --- Rule E2: Fast-Growing Young Incident ---
    fs_dt = parse_datetime(first_seen)
    if not fs_dt and parsed_timestamps:
        fs_dt = parsed_timestamps[0]
    
    if fs_dt:
        age_hours = (now - fs_dt).total_seconds() / 3600.0
        if age_hours < 48.0 and effective_count >= 3 and trend_pct >= 50.0:
            age_formatted = max(1, int(round(age_hours)))
            return True, f"High acceleration: +{trend_pct:.0f}% surge within {age_formatted} hours of first detection."

    return False, None


def compute_incident_intelligence(
    incident: Dict[str, Any],
    complaints: Optional[List[Dict[str, Any]]] = None,
    current_time: Optional[datetime] = None
) -> Dict[str, Any]:
    """
    Computes complete, explainable Incident Intelligence for an incident record.
    """
    now = current_time or datetime.now(timezone.utc)
    comps = complaints or []

    severity = incident.get("severity") or 5
    complaint_count = incident.get("complaint_count") or (len(comps) if comps else 1)
    trend_pct = float(incident.get("trend_pct") or 0.0)
    first_seen = incident.get("first_seen")
    last_seen = incident.get("last_seen")

    # 1. Calculate factor scores
    sev_score = calculate_severity_score(severity)
    impact_score = calculate_impact_score(complaint_count)
    trend_score = calculate_trend_score(trend_pct)
    sla_score = calculate_sla_score(comps, current_time=now)

    # 2. Total Urgency Score (0 - 100)
    raw_total = sev_score + impact_score + trend_score + sla_score
    urgency_score = int(min(100, max(0, raw_total)))
    urgency_level = determine_urgency_level(urgency_score)

    # 3. Emerging Incident Detection
    emerging, emerging_reason = detect_emerging_incident(
        first_seen=first_seen,
        last_seen=last_seen,
        complaint_count=complaint_count,
        trend_pct=trend_pct,
        complaints=comps,
        current_time=now
    )

    # 4. Human-readable explanation
    why_urgent = generate_why_urgent_explanation(
        urgency_level=urgency_level,
        sev_score=sev_score,
        impact_score=impact_score,
        trend_score=trend_score,
        sla_score=sla_score,
        complaint_count=complaint_count,
        trend_pct=trend_pct,
        emerging=emerging
    )

    return {
        "urgency_score": urgency_score,
        "urgency_level": urgency_level,
        "why_urgent": why_urgent,
        "factors": {
            "severity_score": sev_score,
            "impact_score": impact_score,
            "trend_score": trend_score,
            "sla_score": sla_score
        },
        "emerging": emerging,
        "emerging_reason": emerging_reason
    }
