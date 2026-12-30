"""
Pydantic Schemas for Analytics Insights
"""
from pydantic import BaseModel
from typing import List, Dict

class AnalyticsSummary(BaseModel):
    animals_detected: int
    areas_monitored: int
    total_flight_hours: float

class SpeciesDistributionItem(BaseModel):
    species: str
    count: int
    percentage: float
    color: str

class DetectionsOverTime(BaseModel):
    labels: List[str]
    animals: List[int]

class ZoneActivityItem(BaseModel):
    zone_name: str
    detection_count: int

class AccuracyStats(BaseModel):
    avg_confidence: float
    min_confidence: float
    max_confidence: float
    total_detections: int
