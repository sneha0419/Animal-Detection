"""
Environment Telemetry REST Router
"""
from fastapi import APIRouter, HTTPException
from typing import List
from database import get_db, dict_from_row, dicts_from_rows
from models.environment import EnvironmentItem

router = APIRouter(prefix="/environment", tags=["Environment Telemetry"])

@router.get("/latest", response_model=EnvironmentItem)
def get_latest_environment():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM environment ORDER BY recorded_at DESC LIMIT 1")
    row = cursor.fetchone()
    conn.close()
    if not row:
        return {
            "id": 1,
            "temperature_c": 28.0,
            "wind_speed_kmh": 12.0,
            "wind_direction": "NE",
            "humidity_percent": 65.0,
            "visibility_km": 10.0,
            "recorded_at": "2026-08-10 09:40:00",
            "zone_id": "ZONE-A"
        }
    return dict_from_row(row)

@router.get("/history", response_model=List[EnvironmentItem])
def get_environment_history():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM environment ORDER BY recorded_at DESC LIMIT 20")
    rows = cursor.fetchall()
    conn.close()
    return dicts_from_rows(rows)
