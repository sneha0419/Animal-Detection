"""
Pydantic Schemas for Zones & Map Viewport Markers
"""
from pydantic import BaseModel
from typing import List, Dict, Any, Optional

class ZoneItem(BaseModel):
    id: str
    name: str
    boundary_geojson: Dict[str, Any]
    type: str

class MapMarker(BaseModel):
    id: str
    type: str  # drone | detection | village | farm
    title: str
    subtitle: Optional[str] = None
    latitude: float
    longitude: float
    icon_emoji: str
    color: str
    confidence: Optional[str] = None
    time: Optional[str] = None
    detail_id: Optional[str] = None
