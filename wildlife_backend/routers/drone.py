"""
Drone & Telemetry REST Endpoints Router
"""
from fastapi import APIRouter, HTTPException, Query, Path
from typing import Optional, List
from datetime import datetime
from database import get_db, dict_from_row, dicts_from_rows
from models.drone import (
    DroneStatus, DroneLocation, PaginatedTelemetry, TelemetryLogItem,
    FlightPathPoint, DroneCommandRequest, DroneCommandResponse
)

router = APIRouter(prefix="/drone", tags=["Drone & Telemetry"])

@router.get("/status", response_model=List[DroneStatus])
def get_drone_status(id: Optional[str] = Query(None, description="Optional Drone ID filter")):
    conn = get_db()
    cursor = conn.cursor()
    if id:
        cursor.execute("SELECT * FROM drones WHERE id = ?", (id,))
    else:
        cursor.execute("SELECT * FROM drones")
    rows = cursor.fetchall()
    conn.close()
    if id and not rows:
        raise HTTPException(status_code=404, detail=f"Drone {id} not found")
    return dicts_from_rows(rows)

@router.get("/{id}/location", response_model=DroneLocation)
def get_drone_location(id: str = Path(..., description="Drone ID e.g. DRN-001")):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, latitude, longitude, altitude_m, speed_mps, heading_degrees, status FROM drones WHERE id = ?", (id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail=f"Drone {id} not found")
    return dict_from_row(row)

@router.get("/{id}/telemetry", response_model=PaginatedTelemetry)
def get_drone_telemetry(
    id: str = Path(...),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page")
):
    conn = get_db()
    cursor = conn.cursor()
    offset = (page - 1) * limit
    
    cursor.execute("SELECT COUNT(*) as count FROM telemetry_logs WHERE drone_id = ?", (id,))
    total = cursor.fetchone()["count"]

    cursor.execute("""
    SELECT * FROM telemetry_logs WHERE drone_id = ? 
    ORDER BY timestamp DESC LIMIT ? OFFSET ?
    """, (id, limit, offset))
    rows = cursor.fetchall()
    conn.close()

    return {
        "items": dicts_from_rows(rows),
        "page": page,
        "limit": limit,
        "total": total
    }

@router.get("/{id}/flight-path", response_model=List[FlightPathPoint])
def get_drone_flight_path(id: str = Path(...), limit: int = Query(50, le=500)):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT latitude, longitude, altitude_m, timestamp 
    FROM telemetry_logs WHERE drone_id = ? 
    ORDER BY timestamp DESC LIMIT ?
    """, (id, limit))
    rows = cursor.fetchall()
    conn.close()
    return dicts_from_rows(rows)[::-1]  # Return in chronological order

@router.post("/{id}/command", response_model=DroneCommandResponse)
def execute_drone_command(id: str, cmd: DroneCommandRequest):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, status FROM drones WHERE id = ?", (id,))
    drone = cursor.fetchone()
    if not drone:
        conn.close()
        raise HTTPException(status_code=404, detail=f"Drone {id} not found")

    new_status = drone["status"]
    if cmd.command == "START_PATROL":
        new_status = "ACTIVE"
    elif cmd.command == "STOP_PATROL":
        new_status = "IDLE"
    elif cmd.command == "RETURN_TO_HOME":
        new_status = "IDLE"

    cursor.execute("UPDATE drones SET status = ?, last_updated_at = CURRENT_TIMESTAMP WHERE id = ?", (new_status, id))
    conn.commit()
    conn.close()

    return {
        "drone_id": id,
        "command": cmd.command,
        "status": "ACCEPTED",
        "message": f"Command '{cmd.command}' successfully dispatched to drone {id}. New status: {new_status}",
        "timestamp": datetime.now().isoformat()
    }
