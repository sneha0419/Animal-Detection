"""
Animal Detection REST Endpoints Router
"""
import uuid
import asyncio
from fastapi import APIRouter, HTTPException, Query, Path, Header, Depends, UploadFile, File, Form
from typing import Optional, List
from database import get_db, dict_from_row, dicts_from_rows
from config import settings
from services.cloudinary_service import upload_detection_image, is_cloudinary_configured
from models.detection import (
    DetectionItem, PaginatedDetections, DetectionIngestRequest,
    DetectionStatusUpdate, SpeciesItem
)

router = APIRouter(tags=["Animal Detections"])

@router.post("/detections/upload-image")
async def upload_image_file(file: UploadFile = File(...)):
    """
    Upload an image file directly to Cloudinary (or local fallback).
    Returns the public image URL to be used in detection ingestion.
    """
    url = upload_detection_image(file.file, filename=file.filename or "detection.png")
    return {
        "status": "success",
        "url": url,
        "is_cloudinary": is_cloudinary_configured() and url.startswith("http")
    }

@router.get("/species", response_model=List[SpeciesItem])
def get_species_list():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM species ORDER BY common_name ASC")
    rows = cursor.fetchall()
    conn.close()
    return dicts_from_rows(rows)

@router.get("/detections", response_model=PaginatedDetections)
def get_detections(
    page: int = Query(1, ge=1),
    limit: int = Query(500, ge=1, le=1000),
    species: Optional[str] = Query(None, description="Species common name filter e.g. Elephant"),
    min_confidence: Optional[float] = Query(None, ge=0, le=100),
    zone_id: Optional[str] = Query(None),
    drone_id: Optional[str] = Query(None),
    status: Optional[str] = Query(None, description="NEW | REVIEWED | FALSE_POSITIVE"),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None)
):
    conn = get_db()
    cursor = conn.cursor()
    
    query_parts = ["""
    SELECT d.*, s.common_name as species_name, s.scientific_name, z.name as zone_name 
    FROM detections d
    JOIN species s ON d.species_id = s.id
    LEFT JOIN zones z ON d.zone_id = z.id
    WHERE 1=1
    """]
    params = []

    if species:
        query_parts.append("AND (s.common_name LIKE ? OR s.id = ?)")
        params.extend([f"%{species}%", species])
    if min_confidence is not None:
        query_parts.append("AND d.confidence_percent >= ?")
        params.append(min_confidence)
    if zone_id:
        query_parts.append("AND d.zone_id = ?")
        params.append(zone_id)
    if drone_id:
        query_parts.append("AND d.drone_id = ?")
        params.append(drone_id)
    if status:
        query_parts.append("AND d.status = ?")
        params.append(status)
    if date_from:
        query_parts.append("AND d.detected_at >= ?")
        params.append(date_from)
    if date_to:
        query_parts.append("AND d.detected_at <= ?")
        params.append(date_to)

    count_sql = f"SELECT COUNT(*) as total FROM ({' '.join(query_parts)})"
    cursor.execute(count_sql, params)
    total = cursor.fetchone()["total"]

    offset = (page - 1) * limit
    data_sql = f"{' '.join(query_parts)} ORDER BY d.detected_at DESC LIMIT ? OFFSET ?"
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

@router.get("/detections/latest", response_model=DetectionItem)
def get_latest_detection():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT d.*, s.common_name as species_name, s.scientific_name, z.name as zone_name 
    FROM detections d
    JOIN species s ON d.species_id = s.id
    LEFT JOIN zones z ON d.zone_id = z.id
    ORDER BY d.detected_at DESC LIMIT 1
    """)
    row = cursor.fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="No detections found")
    return dict_from_row(row)

@router.get("/detections/{id}", response_model=DetectionItem)
def get_detection_by_id(id: str = Path(...)):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT d.*, s.common_name as species_name, s.scientific_name, z.name as zone_name 
    FROM detections d
    JOIN species s ON d.species_id = s.id
    LEFT JOIN zones z ON d.zone_id = z.id
    WHERE d.id = ?
    """, (id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail=f"Detection {id} not found")
    return dict_from_row(row)

@router.post("/detections", response_model=DetectionItem, status_code=201)
def ingest_ai_detection(
    req: DetectionIngestRequest,
    x_service_token: Optional[str] = Header(None, alias="X-Service-Token")
):
    # Service Auth Token verification for internal AI pipeline
    if x_service_token and x_service_token != settings.SERVICE_AUTH_TOKEN:
        raise HTTPException(status_code=401, detail="Invalid service authorization token")

    conn = get_db()
    cursor = conn.cursor()

    # Find species ID
    cursor.execute("SELECT id FROM species WHERE common_name LIKE ? OR id = ?", (f"%{req.species_name}%", req.species_name))
    spec_row = cursor.fetchone()
    species_id = spec_row["id"] if spec_row else "SPEC-08"

    det_id = f"DET-{uuid.uuid4().hex[:6].upper()}"
    thumb_url = req.thumbnail_url or req.image_url

    cursor.execute("""
    INSERT INTO detections (id, drone_id, species_id, confidence_percent, latitude, longitude, zone_id, image_url, thumbnail_url, video_clip_url, cloudinary_public_id, status, notes)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'NEW', ?)
    """, (det_id, req.drone_id, species_id, req.confidence_percent, req.latitude, req.longitude, req.zone_id or "ZONE-A", req.image_url, thumb_url, req.video_clip_url, req.cloudinary_public_id, req.notes))

    # Also automatically generate warning alert if high confidence or elephant/tiger
    if req.species_name in ["Elephant", "Tiger"] or req.confidence_percent > 90:
        alert_id = f"ALT-{uuid.uuid4().hex[:5].upper()}"
        cursor.execute("""
        INSERT INTO alerts (id, type, severity, title, message, related_detection_id, zone_id, status)
        VALUES (?, 'ANIMAL_DETECTED', 'WARNING', ?, ?, ?, ?, 'ACTIVE')
        """, (alert_id, f"{req.species_name.upper()} DETECTED", f"{req.species_name} spotted with {req.confidence_percent}% confidence.", det_id, req.zone_id or "ZONE-A"))

    conn.commit()

    # Fetch created row
    cursor.execute("""
    SELECT d.*, s.common_name as species_name, s.scientific_name, z.name as zone_name 
    FROM detections d
    JOIN species s ON d.species_id = s.id
    LEFT JOIN zones z ON d.zone_id = z.id
    WHERE d.id = ?
    """, (det_id,))
    created_row = dict_from_row(cursor.fetchone())
    conn.close()

    return created_row

@router.patch("/detections/{id}/status", response_model=DetectionItem)
def update_detection_status(id: str, update: DetectionStatusUpdate):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM detections WHERE id = ?", (id,))
    if not cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=404, detail=f"Detection {id} not found")

    if update.notes:
        cursor.execute("UPDATE detections SET status = ?, notes = ? WHERE id = ?", (update.status, update.notes, id))
    else:
        cursor.execute("UPDATE detections SET status = ? WHERE id = ?", (update.status, id))

    conn.commit()

    cursor.execute("""
    SELECT d.*, 
           COALESCE(s.common_name, 'Unknown') as species_name, 
           COALESCE(s.scientific_name, 'Unknown') as scientific_name, 
           z.name as zone_name 
    FROM detections d
    LEFT JOIN species s ON d.species_id = s.id
    LEFT JOIN zones z ON d.zone_id = z.id
    WHERE d.id = ?
    """, (id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail=f"Detection {id} not found")
    
    updated_row = dict_from_row(row)
    conn.close()

    return updated_row

@router.delete("/detections/{id:path}")
async def delete_detection(id: str):
    """
    Delete a recorded animal detection asset by ID or Cloudinary public_id from SQLite & Cloudinary CDN.
    Uses stored full public_id (including folder) directly for deletion.
    """
    from services.cloudinary_service import delete_cloudinary_asset
    conn = get_db()
    cursor = conn.cursor()
    
    clean_id = id.strip()
    cursor.execute("""
    SELECT id, image_url, cloudinary_public_id 
    FROM detections 
    WHERE id = ? OR image_url LIKE ? OR cloudinary_public_id = ?
    """, (clean_id, f"%{clean_id}%", clean_id))
    row = cursor.fetchone()
    
    if row:
        target_id = row["id"]
        stored_pub_id = row["cloudinary_public_id"]
        img_url = row["image_url"]
        
        cursor.execute("DELETE FROM detections WHERE id = ?", (target_id,))
        conn.commit()
        conn.close()
        
        # Purge from Cloudinary CDN using stored full public_id
        if stored_pub_id:
            delete_cloudinary_asset(stored_pub_id)
        elif "cloudinary.com" in img_url:
            parts = img_url.split("/upload/")
            if len(parts) > 1:
                path_part = parts[1].split(".")[0]
                sub_parts = path_part.split("/")
                full_pub_id = "/".join(sub_parts[1:]) if len(sub_parts) > 1 else sub_parts[0]
                delete_cloudinary_asset(full_pub_id)
            else:
                delete_cloudinary_asset(clean_id)
        else:
            delete_cloudinary_asset(clean_id)

        from websocket.manager import ws_manager
        await ws_manager.broadcast("detection_deleted", {"id": target_id})

        return {
            "status": "success",
            "message": f"Recorded asset {target_id} deleted successfully",
            "id": target_id
        }

    # If not found in SQLite, purge directly from Cloudinary CDN using clean_id
    conn.close()
    delete_cloudinary_asset(clean_id)
    return {
        "status": "success",
        "message": f"Cloudinary CDN asset {clean_id} deleted successfully",
        "id": clean_id
    }

@router.post("/sync/cloudinary")
@router.get("/sync/cloudinary")
async def trigger_cloudinary_sync():
    """Triggers immediate synchronization of all newly added data/assets from Cloudinary into SQLite & JS models."""
    from sync_cloudinary import sync_from_cloudinary
    from websocket.manager import ws_manager
    result = await asyncio.to_thread(sync_from_cloudinary)
    new_added = result.get("new_detections_added", 0) if isinstance(result, dict) else 0
    if new_added > 0:
        await ws_manager.broadcast("cloudinary.data.updated", {
            "new_count": new_added,
            "total_resources": result.get("total_resources_found", 0),
            "message": f"{new_added} newly added assets retrieved from Cloudinary!"
        })
    return result

@router.post("/webhooks/cloudinary")
async def cloudinary_webhook():
    """Webhook listener triggered directly by Cloudinary when new images are uploaded."""
    from sync_cloudinary import sync_from_cloudinary
    from websocket.manager import ws_manager
    result = await asyncio.to_thread(sync_from_cloudinary)
    new_added = result.get("new_detections_added", 0) if isinstance(result, dict) else 0
    if new_added > 0:
        await ws_manager.broadcast("cloudinary.data.updated", {
            "new_count": new_added,
            "message": f"{new_added} newly added assets received via Cloudinary Webhook!"
        })
    return {"status": "received", "sync_summary": result}
