"""
WILDLIFE AI DRONE - Backend Service Main Entrypoint
Exposes REST APIs & WebSocket multiplexer (/ws/live).
"""
import asyncio
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

from config import settings
from database import init_db
from websocket.manager import ws_manager, telemetry_background_simulator

# Import Routers
from routers.drone import router as drone_router
from routers.detection import router as detection_router
from routers.alert import router as alert_router
from routers.zone import router as zone_router
from routers.analytics import router as analytics_router
from routers.environment import router as environment_router
from routers.live_stream import router as live_stream_router
from routers.auth import router as auth_router
from routers.settings import router as settings_router
from routers.dashboard import router as dashboard_router
from routers.cloudinary_gallery import router as cloudinary_gallery_router

from contextlib import asynccontextmanager
import shutil
from database import get_db
from seed_data import seed_database
from sync_cloudinary import sync_from_cloudinary
from websocket.manager import ws_manager, telemetry_background_simulator, cloudinary_background_sync_loop

_db_initialized = False

def ensure_db_ready():
    """Initialize SQLite schema, copy bundled media if running in /tmp, and seed empty DB once."""
    global _db_initialized
    if _db_initialized and os.path.exists(settings.DATABASE_FILE):
        return

    os.makedirs(settings.MEDIA_DIR, exist_ok=True)
    os.makedirs(settings.THUMBNAIL_DIR, exist_ok=True)
    bundled_media = os.path.join(os.path.dirname(os.path.abspath(__file__)), "media")
    if os.path.abspath(settings.MEDIA_DIR) != os.path.abspath(bundled_media) and os.path.exists(bundled_media):
        for fname in os.listdir(bundled_media):
            src = os.path.join(bundled_media, fname)
            dst = os.path.join(settings.MEDIA_DIR, fname)
            if os.path.isfile(src) and not os.path.exists(dst):
                shutil.copy2(src, dst)

    init_db()
    conn = get_db()
    try:
        drone_count = conn.execute("SELECT COUNT(*) FROM drones").fetchone()[0]
    finally:
        conn.close()

    if drone_count == 0:
        seed_database()

    _db_initialized = True

@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_db_ready()
    if not settings.IS_VERCEL:
        # Trigger initial & continuous background Cloudinary sync in long-running server mode
        asyncio.create_task(asyncio.to_thread(sync_from_cloudinary))
        asyncio.create_task(cloudinary_background_sync_loop())
        asyncio.create_task(telemetry_background_simulator())
    print("=====================================================")
    print(" WILDLIFE AI DRONE BACKEND SERVICE IS ONLINE & READY")
    print(" Swagger REST Docs:  http://localhost:8000/docs")
    print(" Cloudinary Gallery: http://localhost:8000/gallery")
    print(" WebSocket Live:     ws://localhost:8000/ws/live")
    print(" Mobile Summary:     http://localhost:8000/api/dashboard/summary")
    print("=====================================================")
    yield

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.PROJECT_VERSION,
    description="Backend API powering Wildlife AI Drone Telemetry, Animal Detection, Maps, Analytics, Alerts, and Settings.",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# CORS Middleware (Allows Web & Mobile clients to connect)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# No-Cache Middleware to force browsers to always fetch fresh static assets & guarantee cold-start DB init
@app.middleware("http")
async def add_no_cache_header(request, call_next):
    ensure_db_ready()
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response

# Create & Mount Static Media Directory
os.makedirs(settings.MEDIA_DIR, exist_ok=True)
os.makedirs(settings.THUMBNAIL_DIR, exist_ok=True)
app.mount("/media", StaticFiles(directory=settings.MEDIA_DIR), name="media")

# Include REST Routers
app.include_router(drone_router, prefix=settings.API_PREFIX)
app.include_router(detection_router, prefix=settings.API_PREFIX)
app.include_router(alert_router, prefix=settings.API_PREFIX)
app.include_router(zone_router, prefix=settings.API_PREFIX)
app.include_router(analytics_router, prefix=settings.API_PREFIX)
app.include_router(environment_router, prefix=settings.API_PREFIX)
app.include_router(live_stream_router, prefix=settings.API_PREFIX)
app.include_router(auth_router, prefix=settings.API_PREFIX)
app.include_router(settings_router, prefix=settings.API_PREFIX)
app.include_router(dashboard_router, prefix=settings.API_PREFIX)
app.include_router(cloudinary_gallery_router)

# WebSocket Endpoint (/ws/live)
@app.websocket("/ws/live")
async def websocket_endpoint(websocket: WebSocket):
    await ws_manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            # Echo ping/pong for mobile battery heartbeats
            await websocket.send_text(f'{{"event": "pong", "message": "acknowledged"}}')
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)

from fastapi.responses import HTMLResponse

# Mount Frontend Static Web Application
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PARENT_DIR = os.path.dirname(BASE_DIR)
FRONTEND_DIR = os.path.join(PARENT_DIR, "frontend")

if os.path.exists(os.path.join(FRONTEND_DIR, "index.html")):
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")
else:
    @app.get("/", response_class=HTMLResponse)
    def backend_root_fallback():
        return """
        <!DOCTYPE html>
        <html lang="en">
        <head><meta charset="UTF-8"><title>WILDLIFE AI DRONE API</title></head>
        <body style="font-family:sans-serif;background:#070A12;color:#E2E8F0;padding:40px;">
          <h1>WILDLIFE AI DRONE Backend Service</h1>
          <p>API is online. Note: Static frontend folder was not bundled in this backend-only root.</p>
          <ul>
            <li><a href="/docs" style="color:#10B981;">Swagger API Docs (/docs)</a></li>
            <li><a href="/gallery" style="color:#10B981;">Cloudinary Gallery (/gallery)</a></li>
            <li><a href="/api/drone/status" style="color:#10B981;">Drone Status (/api/drone/status)</a></li>
            <li><a href="/api/detections" style="color:#10B981;">Detections (/api/detections)</a></li>
          </ul>
        </body>
        </html>
        """



if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
