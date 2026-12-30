"""
Pydantic Schemas for Drone & Telemetry
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class DroneLocation(BaseModel):
    id: str
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    altitude_m: float
    speed_mps: float
    heading_degrees: float
    status: str

class DroneStatus(BaseModel):
    id: str
    name: str
    status: str
    battery_percent: int = Field(..., ge=0, le=100)
    gps_signal: str
    latitude: float
    longitude: float
    altitude_m: float
    speed_mps: float
    heading_degrees: float
    flight_time_seconds: int
    current_zone_id: Optional[str] = None
    last_updated_at: str

class TelemetryLogItem(BaseModel):
    id: int
    drone_id: str
    timestamp: str
    battery_percent: int
    altitude_m: float
    speed_mps: float
    latitude: float
    longitude: float
    heading_degrees: float

class PaginatedTelemetry(BaseModel):
    items: List[TelemetryLogItem]
    page: int
    limit: int
    total: int

class FlightPathPoint(BaseModel):
    latitude: float
    longitude: float
    altitude_m: float
    timestamp: str

class DroneCommandRequest(BaseModel):
    command: str = Field(..., description="START_PATROL | STOP_PATROL | RETURN_TO_HOME | SET_ALTITUDE")
    params: Optional[dict] = None

class DroneCommandResponse(BaseModel):
    drone_id: str
    command: str
    status: str
    message: str
    timestamp: str
