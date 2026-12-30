"""
Alert REST Endpoints Router (Strictly NO Fire types!)
"""
import uuid
from fastapi import APIRouter, HTTPException, Query, Path
from typing import Optional, List
from datetime import datetime
from database import get_db, dict_from_row, dicts_from_rows
from models.alert import AlertItem, PaginatedAlerts, AlertCreateRequest

router = APIRouter(prefix="/alerts", tags=["Alerts System"])

@router.get("", response_model=PaginatedAlerts)
def get_alerts(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    type: Optional[str] = Query(None, description="ANIMAL_DETECTED | DRONE_PATROL_COMPLETE | SYSTEM | LOW_BATTERY | GPS_LOST"),
    severity: Optional[str] = Query(None, description="CRITICAL | WARNING | NORMAL | INFORMATION"),
    status: Optional[str] = Query(None, description="ACTIVE | RESOLVED"),
    zone_id: Optional[str] = Query(None)
):
    conn = get_db()
    cursor = conn.cursor()

    query_parts = ["SELECT * FROM alerts WHERE 1=1"]
    params = []

    if type:
        query_parts.append("AND type = ?")
        params.append(type)
    if severity:
        query_parts.append("AND severity = ?")
        params.append(severity)
    if status:
        query_parts.append("AND status = ?")
        params.append(status)
    if zone_id:
        query_parts.append("AND zone_id = ?")
        params.append(zone_id)

    count_sql = f"SELECT COUNT(*) as total FROM ({' '.join(query_parts)})"
    cursor.execute(count_sql, params)
    total = cursor.fetchone()["total"]

    offset = (page - 1) * limit
    data_sql = f"{' '.join(query_parts)} ORDER BY created_at DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])

    cursor.execute(data_sql, params)
    rows = cursor.fetchall()
    conn.close()

    return {
        "items": dicts_from_rows(rows),
        "page": page,
        "limit": limit,
        "total": total
    }

@router.get("/recent", response_model=List[AlertItem])
def get_recent_alerts(limit: int = Query(5, ge=1, le=20)):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM alerts ORDER BY created_at DESC LIMIT ?", (limit,))
    rows = cursor.fetchall()
    conn.close()
    return dicts_from_rows(rows)

@router.get("/{id}", response_model=AlertItem)
def get_alert_by_id(id: str = Path(...)):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM alerts WHERE id = ?", (id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail=f"Alert {id} not found")
    return dict_from_row(row)

@router.post("", response_model=AlertItem, status_code=201)
def create_system_alert(req: AlertCreateRequest):
    # Validate non-fire type
    allowed_types = ["ANIMAL_DETECTED", "DRONE_PATROL_COMPLETE", "SYSTEM", "LOW_BATTERY", "GPS_LOST"]
    if req.type not in allowed_types:
        raise HTTPException(status_code=400, detail=f"Invalid alert type '{req.type}'. Allowed types: {allowed_types}")

    alert_id = f"ALT-{uuid.uuid4().hex[:5].upper()}"
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
    INSERT INTO alerts (id, type, severity, title, message, related_detection_id, zone_id, status)
    VALUES (?, ?, ?, ?, ?, ?, ?, 'ACTIVE')
    """, (alert_id, req.type, req.severity, req.title, req.message, req.related_detection_id, req.zone_id))

    conn.commit()

    cursor.execute("SELECT * FROM alerts WHERE id = ?", (alert_id,))
    created_row = dict_from_row(cursor.fetchone())
    conn.close()

    return created_row

@router.patch("/{id}/resolve", response_model=AlertItem)
def resolve_alert(id: str = Path(...)):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM alerts WHERE id = ?", (id,))
    if not cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=404, detail=f"Alert {id} not found")

    resolved_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("UPDATE alerts SET status = 'RESOLVED', resolved_at = ? WHERE id = ?", (resolved_time, id))
    conn.commit()

    cursor.execute("SELECT * FROM alerts WHERE id = ?", (id,))
    updated_row = dict_from_row(cursor.fetchone())
    conn.close()

    return updated_row
