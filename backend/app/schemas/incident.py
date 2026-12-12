from typing import Optional, List, Any, Dict
from datetime import datetime
from pydantic import BaseModel, Field
from app.schemas.complaint import ComplaintResponse


class AIResolutionBrief(BaseModel):
    complaint_count: int = 1
    trend_pct: float = 0.0
    location: Optional[str] = None
    common_keywords: List[str] = []
    evidence_samples: List[str] = []
    explanation: str = ""
    recommended_action: str = ""
    generated_at: Optional[str] = None


class IncidentUrgencyFactors(BaseModel):
    severity_score: int = 0
    impact_score: int = 0
    trend_score: int = 0
    sla_score: int = 0


class IncidentIntelligence(BaseModel):
    urgency_score: int = 0
    urgency_level: str = "LOW"
    why_urgent: str = ""
    factors: IncidentUrgencyFactors = IncidentUrgencyFactors()
    emerging: bool = False
    emerging_reason: Optional[str] = None


class IncidentResponse(BaseModel):
    id: str
    title: str
    department: str
    severity: int
    status: str
    complaint_count: int
    first_seen: datetime
    last_seen: datetime
    location_ward: Optional[str] = None
    ai_brief: Optional[Dict[str, Any]] = None
    trend_pct: float = 0.0
    urgency_score: Optional[int] = None
    urgency_level: Optional[str] = None
    why_urgent: Optional[str] = None
    factors: Optional[IncidentUrgencyFactors] = None
    emerging: Optional[bool] = False
    emerging_reason: Optional[str] = None
    intelligence: Optional[IncidentIntelligence] = None
    created_at: datetime
    updated_at: datetime


class IncidentDetailResponse(IncidentResponse):
    complaints: List[ComplaintResponse] = []


class IncidentListResponse(BaseModel):
    total: int
    incidents: List[IncidentResponse]


class SimilarComplaintMatch(BaseModel):
    id: str
    complaint_text: str
    location: Optional[str] = None
    category: Optional[str] = None
    department: Optional[str] = None
    priority: Optional[str] = None
    severity: Optional[int] = None
    status: str
    incident_id: Optional[str] = None
    created_at: Any
    similarity: float
    engine: str


class SimilarComplaintsResponse(BaseModel):
    complaint_id: str
    total_matches: int
    matches: List[SimilarComplaintMatch]
