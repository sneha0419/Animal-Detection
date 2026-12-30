"""
WILDLIFE AI DRONE BACKEND - Database Layer
SQLite connection manager with relational schemas and geospatial bounding box search helpers.
"""
import sqlite3
import json
import os
from typing import List, Dict, Any, Optional
from config import settings

def get_db():
    conn = sqlite3.connect(settings.DATABASE_FILE, timeout=30.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA journal_mode=WAL;")
    except Exception:
        pass
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()

    # 1. Drones Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS drones (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        status TEXT NOT NULL CHECK(status IN ('ACTIVE', 'IDLE', 'CHARGING', 'OFFLINE')),
        battery_percent INTEGER NOT NULL,
        gps_signal TEXT NOT NULL CHECK(gps_signal IN ('STRONG', 'MEDIUM', 'WEAK')),
        latitude REAL NOT NULL,
        longitude REAL NOT NULL,
        altitude_m REAL NOT NULL,
        speed_mps REAL NOT NULL,
        heading_degrees REAL NOT NULL,
        flight_time_seconds INTEGER NOT NULL,
        current_zone_id TEXT,
        last_updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # 2. Telemetry Logs Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS telemetry_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        drone_id TEXT NOT NULL,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        battery_percent INTEGER NOT NULL,
        altitude_m REAL NOT NULL,
        speed_mps REAL NOT NULL,
        latitude REAL NOT NULL,
        longitude REAL NOT NULL,
        heading_degrees REAL NOT NULL,
        FOREIGN KEY (drone_id) REFERENCES drones(id)
    );
    """)

    # 3. Species Reference Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS species (
        id TEXT PRIMARY KEY,
        common_name TEXT NOT NULL UNIQUE,
        scientific_name TEXT NOT NULL,
        icon_key TEXT NOT NULL
    );
    """)

    # 4. Zones Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS zones (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        boundary_geojson TEXT NOT NULL,
        type TEXT NOT NULL CHECK(type IN ('FOREST', 'FARM', 'VILLAGE'))
    );
    """)

    # 5. Animal Detections Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS detections (
        id TEXT PRIMARY KEY,
        drone_id TEXT NOT NULL,
        species_id TEXT NOT NULL,
        confidence_percent REAL NOT NULL,
        latitude REAL NOT NULL,
        longitude REAL NOT NULL,
        zone_id TEXT NOT NULL,
        image_url TEXT NOT NULL,
        thumbnail_url TEXT NOT NULL,
        video_clip_url TEXT,
        cloudinary_public_id TEXT,
        detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        status TEXT NOT NULL CHECK(status IN ('NEW', 'REVIEWED', 'FALSE_POSITIVE', 'NEEDS_REVIEW')),
        notes TEXT,
        FOREIGN KEY (drone_id) REFERENCES drones(id),
        FOREIGN KEY (species_id) REFERENCES species(id),
        FOREIGN KEY (zone_id) REFERENCES zones(id)
    );
    """)

    # 6. Alerts Table (Strictly NO Fire types!)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS alerts (
        id TEXT PRIMARY KEY,
        type TEXT NOT NULL CHECK(type IN ('ANIMAL_DETECTED', 'DRONE_PATROL_COMPLETE', 'SYSTEM', 'LOW_BATTERY', 'GPS_LOST')),
        severity TEXT NOT NULL CHECK(severity IN ('CRITICAL', 'WARNING', 'NORMAL', 'INFORMATION')),
        title TEXT NOT NULL,
        message TEXT NOT NULL,
        related_detection_id TEXT,
        zone_id TEXT,
        status TEXT NOT NULL CHECK(status IN ('ACTIVE', 'RESOLVED')),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        resolved_at TIMESTAMP,
        FOREIGN KEY (related_detection_id) REFERENCES detections(id),
        FOREIGN KEY (zone_id) REFERENCES zones(id)
    );
    """)

    # Schema migration for existing DB
    try:
        cursor.execute("ALTER TABLE detections ADD COLUMN cloudinary_public_id TEXT")
    except Exception:
        pass

    # 7. Environment Snapshots Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS environment (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        temperature_c REAL NOT NULL,
        wind_speed_kmh REAL NOT NULL,
        wind_direction TEXT DEFAULT 'NE',
        humidity_percent REAL NOT NULL,
        visibility_km REAL NOT NULL,
        recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        zone_id TEXT,
        FOREIGN KEY (zone_id) REFERENCES zones(id)
    );
    """)

    # 8. Users Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        role TEXT NOT NULL CHECK(role IN ('ADMIN', 'RESEARCHER', 'VIEWER')),
        password_hash TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # 9. System Settings Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS settings (
        id INTEGER PRIMARY KEY DEFAULT 1,
        drone_settings TEXT NOT NULL,
        camera_settings TEXT NOT NULL,
        notification_settings TEXT NOT NULL,
        alert_preferences TEXT NOT NULL,
        map_settings TEXT NOT NULL,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    conn.commit()
    conn.close()

def dict_from_row(row: Optional[sqlite3.Row]) -> Optional[Dict[str, Any]]:
    if row is None:
        return None
    return dict(row)

def dicts_from_rows(rows: List[sqlite3.Row]) -> List[Dict[str, Any]]:
    return [dict(r) for r in rows]
