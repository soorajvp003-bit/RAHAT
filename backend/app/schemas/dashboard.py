from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class DashboardStatsResponse(BaseModel):
    total_complaints: int
    pending: int
    in_progress: int
    resolved: int
    high_priority: int
    critical: int
    escalated: int
    total_incidents: int
    active_incidents: int
    departments_count: int
    officers_count: int


class DepartmentResponse(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    default_sla: int


class OfficerResponse(BaseModel):
    id: str
    name: str
    department: str
    email: str
    status: str
