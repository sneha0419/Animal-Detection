"""
Pydantic Schemas for Alerts (Strictly NO Fire types!)
"""
from pydantic import BaseModel, Field
from typing import Optional, List

class AlertCreateRequest(BaseModel):
    type: str = Field(..., description="ANIMAL_DETECTED | DRONE_PATROL_COMPLETE | SYSTEM | LOW_BATTERY | GPS_LOST")
    severity: str = Field(..., description="CRITICAL | WARNING | NORMAL | INFORMATION")
    title: str
    message: str
    related_detection_id: Optional[str] = None
    zone_id: Optional[str] = None

class AlertItem(BaseModel):
    id: str
    type: str
    severity: str
    title: str
    message: str
    related_detection_id: Optional[str] = None
    zone_id: Optional[str] = None
    status: str
    created_at: str
    resolved_at: Optional[str] = None

class PaginatedAlerts(BaseModel):
    items: List[AlertItem]
    page: int
    limit: int
    total: int
