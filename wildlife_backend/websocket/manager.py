"""
WILDLIFE AI DRONE BACKEND - Real-time WebSocket Connection Manager
Multiplexed single socket endpoint (/ws/live) broadcasting live telemetry, detection, and alert frames.
"""
import asyncio
import json
import random
from typing import List
from fastapi import WebSocket, WebSocketDisconnect
from database import get_db

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        print(f"[WebSocket] New client connected. Total connections: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
            print(f"[WebSocket] Client disconnected. Total connections: {len(self.active_connections)}")

    async def broadcast(self, event_type: str, data: dict):
        if not self.active_connections:
            return
        payload = json.dumps({
            "event": event_type,
            "data": data,
            "timestamp": asyncio.get_event_loop().time()
        })
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_text(payload)
            except Exception:
                disconnected.append(connection)
        for dead in disconnected:
            self.disconnect(dead)

ws_manager = ConnectionManager()

async def telemetry_background_simulator():
    """Background simulator loop updating drone telemetry and emitting live WebSocket events."""
    while True:
        await asyncio.sleep(2.5)  # 2.5 second telemetry tick
        if ws_manager.active_connections:
            try:
                conn = get_db()
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM drones WHERE id='DRN-001'")
                drone = cursor.fetchone()
                if drone:
                    d = dict(drone)
                    
                    # Simulated small position drift
                    new_lat = d["latitude"] + (random.random() - 0.5) * 0.0001
                    new_lng = d["longitude"] + (random.random() - 0.5) * 0.0001
                    new_speed = round(8.0 + (random.random() - 0.5) * 0.6, 1)
                    new_alt = round(45.0 + (random.random() - 0.5) * 1.5, 1)
                    new_flight_time = d["flight_time_seconds"] + 2

                    cursor.execute("""
                    UPDATE drones SET 
                        latitude=?, longitude=?, speed_mps=?, altitude_m=?, flight_time_seconds=?, last_updated_at=CURRENT_TIMESTAMP
                    WHERE id='DRN-001'
                    """, (new_lat, new_lng, new_speed, new_alt, new_flight_time))

                    # Insert log row
                    cursor.execute("""
                    INSERT INTO telemetry_logs (drone_id, battery_percent, altitude_m, speed_mps, latitude, longitude, heading_degrees)
                    VALUES ('DRN-001', ?, ?, ?, ?, ?, ?)
                    """, (d["battery_percent"], new_alt, new_speed, new_lat, new_lng, d["heading_degrees"]))
                    
                    conn.commit()

                    # Broadcast WS telemetry event
                    await ws_manager.broadcast("drone.telemetry.updated", {
                        "drone_id": "DRN-001",
                        "battery": d["battery_percent"],
                        "altitude": new_alt,
                        "speed": new_speed,
                        "heading": d["heading_degrees"],
                        "flight_time_seconds": new_flight_time,
                        "gps": {"latitude": new_lat, "longitude": new_lng}
                    })

                conn.close()
            except Exception as e:
                print(f"[Simulator Error]: {e}")

async def cloudinary_background_sync_loop():
    """Background task polling Cloudinary API periodically for newly added images/media."""
    await asyncio.sleep(5)  # initial startup delay
    while True:
        try:
            from sync_cloudinary import sync_from_cloudinary
            res = await asyncio.to_thread(sync_from_cloudinary)
            if isinstance(res, dict) and res.get("status") == "success":
                new_added = res.get("new_detections_added", 0)
                if new_added > 0:
                    print(f"[Cloudinary Sync Loop] Detected {new_added} newly added items in Cloudinary!")
                    await ws_manager.broadcast("cloudinary.data.updated", {
                        "new_count": new_added,
                        "total_resources": res.get("total_resources_found", 0),
                        "message": f"{new_added} newly added data retrieved from Cloudinary!"
                    })
        except Exception as ex:
            print(f"[Cloudinary Sync Loop Error]: {ex}")

        await asyncio.sleep(15)  # Poll Cloudinary every 15 seconds for newly added data
