"""
Pydantic Schemas for System & User Settings
"""
from pydantic import BaseModel
from typing import Dict, Any, Optional

class SystemSettings(BaseModel):
    drone_settings: Dict[str, Any]
    camera_settings: Dict[str, Any]
    notification_settings: Dict[str, Any]
    alert_preferences: Dict[str, Any]
    map_settings: Dict[str, Any]

class SystemSettingsPatch(BaseModel):
    drone_settings: Optional[Dict[str, Any]] = None
    camera_settings: Optional[Dict[str, Any]] = None
    notification_settings: Optional[Dict[str, Any]] = None
    alert_preferences: Optional[Dict[str, Any]] = None
    map_settings: Optional[Dict[str, Any]] = None
