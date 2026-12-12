from typing import Optional, List, Any
from datetime import datetime
from pydantic import BaseModel, Field


class ComplaintCreateRequest(BaseModel):
    complaint_text: str = Field(..., min_length=5, description="Raw complaint text submitted by citizen")
    location: Optional[str] = Field(None, description="Location or ward name")
    category: Optional[str] = Field(None, description="Pre-selected category if provided")


class ComplaintAssignRequest(BaseModel):
    assigned_department: str = Field(..., min_length=2, description="Target municipal department")
    assigned_officer: str = Field(..., min_length=2, description="Assigned officer name")
    notes: Optional[str] = Field(None, description="Optional assignment notes or instructions")


class ComplaintStatusUpdateRequest(BaseModel):
    status: str = Field(..., description="New complaint status")
    notes: Optional[str] = Field(None, description="Optional officer notes regarding the status change")


class ComplaintResolveRequest(BaseModel):
    resolution_notes: str = Field(..., min_length=5, description="Detailed explanation of resolution action taken")
    officer_name: Optional[str] = Field(None, description="Officer performing the resolution")


class ComplaintEscalateRequest(BaseModel):
    reason: Optional[str] = Field(None, description="Reason for escalation or additional officer instructions")
    officer_name: Optional[str] = Field(None, description="Officer performing the manual escalation")


class SLAMetrics(BaseModel):
    sla_state: str
    escalation_status: str
    is_escalated: bool
    is_overdue: bool
    time_remaining_seconds: float
    time_remaining_formatted: str
    percentage_remaining: float
    deadline: Optional[datetime] = None


class TimelineEvent(BaseModel):
    id: str
    complaint_id: str
    action: str
    description: str
    actor: str
    created_at: datetime


class ComplaintResponse(BaseModel):
    id: str
    complaint_text: str
    location: Optional[str] = None
    category: Optional[str] = None
    department: Optional[str] = None
    priority: Optional[str] = None
    severity: Optional[int] = None
    sentiment: Optional[str] = None
    summary: Optional[str] = None
    recommended_action: Optional[str] = None
    sla_hours: Optional[int] = 48
    deadline: Optional[datetime] = None
    status: str
    assigned_department: Optional[str] = None
    assigned_officer: Optional[str] = None
    incident_id: Optional[str] = None
    escalation_status: str
    sla_metrics: Optional[SLAMetrics] = None
    reasoning: List[str] = []
    is_fallback: Optional[bool] = False
    created_at: datetime
    updated_at: datetime
    resolved_at: Optional[datetime] = None


class ComplaintDetailResponse(ComplaintResponse):
    timeline: List[TimelineEvent] = []



class ComplaintListResponse(BaseModel):
    total: int
    complaints: List[ComplaintResponse]
