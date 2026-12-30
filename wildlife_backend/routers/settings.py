"""
System & User Settings REST Router
"""
import json
from fastapi import APIRouter, HTTPException
from database import get_db
from models.settings import SystemSettings, SystemSettingsPatch

router = APIRouter(prefix="/settings", tags=["System Settings"])

@router.get("", response_model=SystemSettings)
def get_system_settings():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM settings WHERE id = 1")
    row = cursor.fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Settings not initialized")
    
    d = dict(row)
    return {
        "drone_settings": json.loads(d["drone_settings"]),
        "camera_settings": json.loads(d["camera_settings"]),
        "notification_settings": json.loads(d["notification_settings"]),
        "alert_preferences": json.loads(d["alert_preferences"]),
        "map_settings": json.loads(d["map_settings"])
    }

@router.patch("", response_model=SystemSettings)
def patch_system_settings(patch: SystemSettingsPatch):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM settings WHERE id = 1")
    row = cursor.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Settings record not found")

    d = dict(row)
    current_ds = json.loads(d["drone_settings"])
    current_cs = json.loads(d["camera_settings"])
    current_ns = json.loads(d["notification_settings"])
    current_ap = json.loads(d["alert_preferences"])
    current_ms = json.loads(d["map_settings"])

    if patch.drone_settings is not None:
        current_ds.update(patch.drone_settings)
    if patch.camera_settings is not None:
        current_cs.update(patch.camera_settings)
    if patch.notification_settings is not None:
        current_ns.update(patch.notification_settings)
    if patch.alert_preferences is not None:
        current_ap.update(patch.alert_preferences)
    if patch.map_settings is not None:
        current_ms.update(patch.map_settings)

    cursor.execute("""
    UPDATE settings SET
        drone_settings = ?,
        camera_settings = ?,
        notification_settings = ?,
        alert_preferences = ?,
        map_settings = ?,
        updated_at = CURRENT_TIMESTAMP
    WHERE id = 1
    """, (json.dumps(current_ds), json.dumps(current_cs), json.dumps(current_ns), json.dumps(current_ap), json.dumps(current_ms)))

    conn.commit()
    conn.close()

    return {
        "drone_settings": current_ds,
        "camera_settings": current_cs,
        "notification_settings": current_ns,
        "alert_preferences": current_ap,
        "map_settings": current_ms
    }
