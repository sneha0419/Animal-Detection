"""
Pydantic Schemas for Animal Detections
"""
from pydantic import BaseModel, Field
from typing import Optional, List

class SpeciesItem(BaseModel):
    id: str
    common_name: str
    scientific_name: str
    icon_key: str

class DetectionIngestRequest(BaseModel):
    drone_id: str
    species_name: str
    confidence_percent: float = Field(..., ge=0, le=100)
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    zone_id: Optional[str] = "ZONE-A"
    image_url: str
    thumbnail_url: Optional[str] = None
    video_clip_url: Optional[str] = None
    cloudinary_public_id: Optional[str] = None
    notes: Optional[str] = None

class DetectionItem(BaseModel):
    id: str
    drone_id: str
    species_id: str
    species_name: str
    scientific_name: str
    confidence_percent: float
    latitude: float
    longitude: float
    zone_id: str
    zone_name: Optional[str] = None
    image_url: str
    thumbnail_url: str
    video_clip_url: Optional[str] = None
    cloudinary_public_id: Optional[str] = None
    detected_at: str
    status: str
    notes: Optional[str] = None

class PaginatedDetections(BaseModel):
    items: List[DetectionItem]
    page: int
    limit: int
    total: int

class DetectionStatusUpdate(BaseModel):
    status: str = Field(..., description="NEW | REVIEWED | FALSE_POSITIVE | NEEDS_REVIEW")
    notes: Optional[str] = None
