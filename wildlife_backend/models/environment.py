"""
Pydantic Schemas for Environment Telemetry
"""
from pydantic import BaseModel
from typing import Optional, List

class EnvironmentItem(BaseModel):
    id: int
    temperature_c: float
    wind_speed_kmh: float
    wind_direction: str
    humidity_percent: float
    visibility_km: float
    recorded_at: str
    zone_id: Optional[str] = None
