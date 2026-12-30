"""
WILDLIFE AI DRONE BACKEND - Seed Data Generator
Populates initial SQLite database tables with rich demo telemetry, detections, zones, alerts, users, and settings.
"""
import sqlite3
import json
import hashlib
from database import get_db, init_db

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode('utf-8')).hexdigest()

def seed_database():
    init_db()
    conn = get_db()
    cursor = conn.cursor()

    # 1. Species Reference Data (10 Target Animals + UNKNOWN Fallback)
    species_list = [
        ('SPEC-00', 'UNKNOWN', 'Unclassified Wildlife Asset', 'help-circle'),
        ('SPEC-01', 'Cow', 'Bos taurus', 'cow'),
        ('SPEC-02', 'Elephant', 'Elephas maximus', 'elephant'),
        ('SPEC-03', 'Bird', 'Avian Fauna', 'bird'),
        ('SPEC-04', 'Cat', 'Felis catus', 'cat'),
        ('SPEC-05', 'Dog', 'Canis lupus familiaris', 'dog'),
        ('SPEC-06', 'Horse', 'Equus caballus', 'horse'),
        ('SPEC-07', 'Sheep', 'Ovis aries', 'sheep'),
        ('SPEC-08', 'Bear', 'Melursus ursinus', 'bear'),
        ('SPEC-09', 'Zebra', 'Equus quagga', 'zebra'),
        ('SPEC-10', 'Giraffe', 'Giraffa camelopardalis', 'giraffe')
    ]
    cursor.execute("DELETE FROM species")
    cursor.executemany("""
    INSERT OR REPLACE INTO species (id, common_name, scientific_name, icon_key)
    VALUES (?, ?, ?, ?)
    """, species_list)

    # 2. Zones Reference Data
    zones = [
        ('ZONE-A', 'Forest Zone A', json.dumps({
            "type": "Polygon",
            "coordinates": [[[80.6420, 16.5120], [80.6490, 16.5140], [80.6520, 16.5080], [80.6480, 16.5020], [80.6410, 16.5050], [80.6420, 16.5120]]]
        }), 'FOREST'),
        ('ZONE-B', 'Forest Zone B', json.dumps({
            "type": "Polygon",
            "coordinates": [[[80.6500, 16.5130], [80.6570, 16.5150], [80.6580, 16.5070], [80.6520, 16.5050], [80.6500, 16.5130]]]
        }), 'FOREST'),
        ('ZONE-FARM', 'Farm Area Buffer', json.dumps({
            "type": "Polygon",
            "coordinates": [[[80.6440, 16.5000], [80.6530, 16.5020], [80.6540, 16.4960], [80.6450, 16.4950], [80.6440, 16.5000]]]
        }), 'FARM'),
        ('ZONE-VILLAGE', 'Greenwood Village', json.dumps({
            "type": "Point",
            "coordinates": [80.6510, 16.4980]
        }), 'VILLAGE')
    ]
    cursor.executemany("""
    INSERT OR REPLACE INTO zones (id, name, boundary_geojson, type)
    VALUES (?, ?, ?, ?)
    """, zones)

    # 3. Drones Data
    cursor.execute("""
    INSERT OR REPLACE INTO drones 
    (id, name, status, battery_percent, gps_signal, latitude, longitude, altitude_m, speed_mps, heading_degrees, flight_time_seconds, current_zone_id)
    VALUES ('DRN-001', 'Surveillance Quadcopter Alpha', 'ACTIVE', 87, 'STRONG', 16.5070, 80.6495, 45.0, 8.2, 142.0, 1104, 'ZONE-A')
    """)
    cursor.execute("""
    INSERT OR REPLACE INTO drones 
    (id, name, status, battery_percent, gps_signal, latitude, longitude, altitude_m, speed_mps, heading_degrees, flight_time_seconds, current_zone_id)
    VALUES ('DRN-002', 'Backup Drone Bravo', 'IDLE', 100, 'STRONG', 16.4980, 80.6510, 0.0, 0.0, 0.0, 0, 'ZONE-VILLAGE')
    """)

    # 4. Initial Telemetry Logs
    telemetry_samples = [
        ('DRN-001', 87, 45.0, 8.2, 16.5070, 80.6495, 142.0),
        ('DRN-001', 88, 44.5, 8.0, 16.5068, 80.6492, 140.0),
        ('DRN-001', 88, 45.2, 8.4, 16.5065, 80.6488, 138.0),
        ('DRN-001', 89, 45.0, 8.1, 16.5062, 80.6480, 135.0)
    ]
    cursor.executemany("""
    INSERT INTO telemetry_logs (drone_id, battery_percent, altitude_m, speed_mps, latitude, longitude, heading_degrees)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """, telemetry_samples)

    conn.commit()

    # 5. Sync Cloudinary Assets into Detections Table (when credentials exist)
    try:
        from config import settings
        if settings.CLOUDINARY_CLOUD_NAME and settings.CLOUDINARY_API_KEY and settings.CLOUDINARY_API_SECRET:
            from sync_cloudinary import sync_from_cloudinary
            sync_from_cloudinary()
    except Exception as e:
        print(f"[WARN] Cloudinary seed sync warning: {e}")

    # Populate baseline demo detections if detections table is empty (e.g. serverless cold start without .env)
    cursor.execute("SELECT COUNT(*) FROM detections")
    if cursor.fetchone()[0] == 0:
        demo_detections = [
            ('DET-1092', 'DRN-001', 'SPEC-02', 96.4, 16.5062, 80.6480, 'ZONE-A',
             '/media/detected_elephant.png', '/media/detected_elephant.png', None, None,
             '2026-08-10 10:42:00', 'NEW', 'Herd of Asian Elephants detected near Forest Zone A'),
            ('DET-1090', 'DRN-001', 'SPEC-06', 92.8, 16.5045, 80.6450, 'ZONE-B',
             '/media/drone_surveillance.png', '/media/drone_surveillance.png', None, None,
             '2026-08-10 10:30:00', 'REVIEWED', 'Aerial wildlife patrol sighting in Sector B'),
            ('DET-1089', 'DRN-001', 'SPEC-01', 94.1, 16.5030, 80.6530, 'ZONE-FARM',
             '/media/detected_deer.png', '/media/detected_deer.png', None, None,
             '2026-08-10 10:15:00', 'REVIEWED', 'Wildlife movement detected near Farm Area Buffer')
        ]
        cursor.executemany("""
        INSERT OR IGNORE INTO detections
        (id, drone_id, species_id, confidence_percent, latitude, longitude, zone_id,
         image_url, thumbnail_url, video_clip_url, cloudinary_public_id, detected_at, status, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, demo_detections)

    # 6. Alerts Data (NO Fire Alerts!)
    alerts = [
        ('ALT-502', 'ANIMAL_DETECTED', 'WARNING', 'ELEPHANT DETECTED NEAR FARM',
         'Herd of 3 Asian Elephants detected within 200m of agricultural fence.', 'DET-1092', 'ZONE-FARM', 'ACTIVE', '2026-08-10 09:40:00', None),
        ('ALT-503', 'DRONE_PATROL_COMPLETE', 'NORMAL', 'DRONE PATROL ZONE A COMPLETED',
         'Grid sector patrol 4B finished cleanly. Returning flight path.', None, 'ZONE-A', 'RESOLVED', '2026-08-10 09:30:00', '2026-08-10 09:32:00'),
        ('ALT-504', 'SYSTEM', 'INFORMATION', 'SYSTEM TELEMETRY LINK ESTABLISHED',
         'GPS lock updated: 14 Satellites connected. High accuracy RTK enabled.', None, None, 'RESOLVED', '2026-08-10 09:00:00', '2026-08-10 09:01:00')
    ]
    cursor.executemany("""
    INSERT OR REPLACE INTO alerts 
    (id, type, severity, title, message, related_detection_id, zone_id, status, created_at, resolved_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, alerts)

    # 7. Environment Snapshot Data
    cursor.execute("""
    INSERT INTO environment (temperature_c, wind_speed_kmh, wind_direction, humidity_percent, visibility_km, zone_id)
    VALUES (28.0, 12.0, 'NE', 65.0, 10.0, 'ZONE-A')
    """)

    # 8. Users Data
    users = [
        ('USR-001', 'Admin Officer', 'admin@wildlife.ai', 'ADMIN', hash_password('admin123')),
        ('USR-002', 'Wildlife Researcher', 'researcher@wildlife.ai', 'RESEARCHER', hash_password('researcher123')),
        ('USR-003', 'Ranger Viewer', 'viewer@wildlife.ai', 'VIEWER', hash_password('viewer123'))
    ]
    cursor.executemany("""
    INSERT OR REPLACE INTO users (id, name, email, role, password_hash)
    VALUES (?, ?, ?, ?, ?)
    """, users)

    # 9. System Settings Data
    default_drone_settings = json.dumps({"max_altitude_m": 120, "return_home_battery_percent": 20, "max_speed_mps": 15})
    default_camera_settings = json.dumps({"resolution": "4K", "fps": 60, "thermal_mode": False})
    default_notification_settings = json.dumps({"email_alerts": True, "push_notifications": True, "sms_critical": True})
    default_alert_preferences = json.dumps({"min_confidence_animal": 80, "auto_alert_elephants": True})
    default_map_settings = json.dumps({"default_zoom": 14, "style": "dark", "show_zones": True})

    cursor.execute("""
    INSERT OR REPLACE INTO settings 
    (id, drone_settings, camera_settings, notification_settings, alert_preferences, map_settings)
    VALUES (1, ?, ?, ?, ?, ?)
    """, (default_drone_settings, default_camera_settings, default_notification_settings, default_alert_preferences, default_map_settings))

    conn.commit()
    conn.close()
    print("Database successfully initialized and populated with seed data!")

if __name__ == "__main__":
    seed_database()
