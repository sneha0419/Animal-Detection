"""
Zone & Map Markers REST Router
"""
import json
from fastapi import APIRouter, HTTPException, Query, Path
from typing import List, Optional
from database import get_db, dict_from_row, dicts_from_rows
from models.zone import ZoneItem, MapMarker

router = APIRouter(tags=["Map & Zones"])

@router.get("/zones", response_model=List[ZoneItem])
def get_all_zones():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM zones")
    rows = cursor.fetchall()
    conn.close()
    
    result = []
    for r in rows:
        d = dict(r)
        d["boundary_geojson"] = json.loads(d["boundary_geojson"])
        result.append(d)
    return result

@router.get("/zones/{id}", response_model=ZoneItem)
def get_zone_by_id(id: str = Path(...)):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM zones WHERE id = ?", (id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail=f"Zone {id} not found")
    d = dict(row)
    d["boundary_geojson"] = json.loads(d["boundary_geojson"])
    return d

@router.get("/map/markers", response_model=List[MapMarker])
def get_map_markers(
    min_lat: Optional[float] = Query(None),
    max_lat: Optional[float] = Query(None),
    min_lng: Optional[float] = Query(None),
    max_lng: Optional[float] = Query(None)
):
    """Combines drone, detection, and landmark markers for map rendering."""
    conn = get_db()
    cursor = conn.cursor()
    markers = []

    # 1. Drone Marker
    cursor.execute("SELECT id, name, latitude, longitude, status, battery_percent FROM drones WHERE id='DRN-001'")
    drone = cursor.fetchone()
    if drone:
        d = dict(drone)
        markers.append({
            "id": d["id"],
            "type": "drone",
            "title": f"DRONE {d['id']}",
            "subtitle": f"Status: {d['status']} | Battery: {d['battery_percent']}%",
            "latitude": d["latitude"],
            "longitude": d["longitude"],
            "icon_emoji": "🛩️",
            "color": "#10B981",
            "confidence": "ACTIVE",
            "time": "NOW",
            "detail_id": d["id"]
        })

    # 2. Animal Detections
    cursor.execute("""
    SELECT d.id, d.latitude, d.longitude, d.confidence_percent, d.detected_at, s.common_name as species_name 
    FROM detections d
    JOIN species s ON d.species_id = s.id
    ORDER BY d.detected_at DESC LIMIT 10
    """)
    det_rows = cursor.fetchall()
    emoji_map = {"Elephant": "🐘", "Tiger": "🐅", "Deer": "🦌", "Leopard": "🐆", "Wild Boar": "🐗", "Bear": "🐻"}
    for det in det_rows:
        dt = dict(det)
        markers.append({
            "id": dt["id"],
            "type": "detection",
            "title": f"{dt['species_name']} Detected",
            "subtitle": f"Confidence: {dt['confidence_percent']}%",
            "latitude": dt["latitude"],
            "longitude": dt["longitude"],
            "icon_emoji": emoji_map.get(dt["species_name"], "🐾"),
            "color": "#10B981" if dt["species_name"] == "Elephant" else "#F59E0B",
            "confidence": f"{dt['confidence_percent']}%",
            "time": dt["detected_at"].split()[1] if " " in dt["detected_at"] else dt["detected_at"],
            "detail_id": dt["id"]
        })

    # 3. Village Landmark
    markers.append({
        "id": "VILLAGE-1",
        "type": "village",
        "title": "Greenwood Village",
        "subtitle": "Monitored Buffer Perimeter",
        "latitude": 16.4980,
        "longitude": 80.6510,
        "icon_emoji": "🏠",
        "color": "#64748B",
        "confidence": "SAFE",
        "time": "Base",
        "detail_id": None
    })

    conn.close()

    # Optional viewport filtering
    if min_lat is not None and max_lat is not None and min_lng is not None and max_lng is not None:
        markers = [m for m in markers if min_lat <= m["latitude"] <= max_lat and min_lng <= m["longitude"] <= max_lng]

    return markers
