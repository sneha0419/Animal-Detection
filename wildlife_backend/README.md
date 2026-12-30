# WILDLIFE AI DRONE — BACKEND SERVICE DOCUMENTATION

High-performance, asynchronous REST API & WebSocket backend service powering the **Wildlife AI Drone Surveillance System**.

> [!NOTE]
> **Fire Module Exclusion**: Fire detection models, fire alert severities, and `/api/fire/*` routes are explicitly excluded from this backend pass as specified in section 8 of the prompt requirements.

---

## 🚀 Quick Start Guide

### 1. Prerequisites
- Python 3.10+
- FastAPI, Uvicorn, SQLite3, PyJWT, Pydantic

### 2. Database Setup & Seeding
Initialize SQLite database (`wildlife_drone.db`) and seed initial wildlife telemetry, species references, zones, detections, and alerts:
```bash
python seed_data.py
```

### 3. Launch Backend Service
```bash
python main.py
```
Or via Uvicorn CLI:
```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

---

## 🌐 Endpoint & Interactive Documentation Links

| Interface | URL / Access Point | Description |
|---|---|---|
| **Swagger UI REST Docs** | `http://localhost:8000/docs` | Interactive API explorer & test runner |
| **ReDoc OpenAPI Docs** | `http://localhost:8000/redoc` | Full structured API specification |
| **OpenAPI 3.0 Spec File** | `openapi.json` | Exported JSON schema definition |
| **Mobile Summary Call** | `http://localhost:8000/api/dashboard/summary` | Lightweight single-call payload |
| **WebSocket Multiplexer** | `ws://localhost:8000/ws/live` | Real-time live telemetry & push channel |

---

## 📡 REST API Reference

### 🚁 Drone & Telemetry
- `GET /api/drone/status` — Get status of all drones (or `?id=DRN-001`).
- `GET /api/drone/{id}/location` — Live GPS coordinates, altitude, speed, heading.
- `GET /api/drone/{id}/telemetry` — Paginated telemetry logs (`page`, `limit`).
- `GET /api/drone/{id}/flight-path` — Chronological lat/lng coordinates array for map line drawing.
- `POST /api/drone/{id}/command` — Dispatch commands (`START_PATROL`, `STOP_PATROL`, `RETURN_TO_HOME`).

### 🐾 Animal Detections (Strictly No Fire)
- `GET /api/detections` — Paginated list. Filters: `species`, `min_confidence`, `zone_id`, `drone_id`, `status`, `date_from`, `date_to`.
- `GET /api/detections/latest` — Most recent detection record.
- `GET /api/detections/{id}` — Full detection details (high-res image, thumbnail, GPS, altitude, notes).
- `POST /api/detections` — Ingest new detection from AI pipeline (`X-Service-Token` auth required).
- `PATCH /api/detections/{id}/status` — Update detection status (`NEW`, `REVIEWED`, `FALSE_POSITIVE`).
- `GET /api/species` — Supported wildlife species list.

### 🔔 Alerts (Excluding Fire)
- `GET /api/alerts` — Paginated alerts. Filters: `type`, `severity`, `status`, `zone_id`.
- `GET /api/alerts/recent` — Top N recent alerts for dashboard widget.
- `GET /api/alerts/{id}` — Get single alert detail.
- `PATCH /api/alerts/{id}/resolve` — Mark alert status as `RESOLVED`.
- `POST /api/alerts` — System/Internal alert creation (`ANIMAL_DETECTED`, `DRONE_PATROL_COMPLETE`, `SYSTEM`, `LOW_BATTERY`, `GPS_LOST`).

### 🗺️ Map & Zones
- `GET /api/zones` — All forest zones, farm buffers, and village coordinates with boundary GeoJSON polygons.
- `GET /api/zones/{id}` — Zone details.
- `GET /api/map/markers` — Combined drone, animal detection, and village markers for map viewport rendering.

### 📈 Analytics & Environment
- `GET /api/analytics/summary` — Weekly summary stats (animals detected, areas monitored, total flight hours).
- `GET /api/analytics/species-distribution` — Species percentage distribution for donut chart.
- `GET /api/analytics/detections-over-time` — Timeline detection counts for line chart.
- `GET /api/analytics/zone-activity` — Detection counts per forest zone.
- `GET /api/analytics/accuracy-stats` — Average, minimum, and maximum confidence metrics.
- `GET /api/environment/latest` — Current temperature, wind speed/direction, humidity, visibility.
- `GET /api/environment/history` — Historical weather telemetry.

### 📱 Mobile Summary & Camera Stream
- `GET /api/dashboard/summary` — Mobile-optimized single request payload bundling drone status + latest detection + recent alerts + weekly summary.
- `GET /api/live-stream` — HLS/WebRTC camera stream URLs & authentication tokens.

### 🔑 Auth & Users
- `POST /api/auth/login` — Login with email & password, returns JWT tokens (`access_token`, `refresh_token`).
- `POST /api/auth/refresh` — Issue fresh access token using refresh token.
- `GET /api/auth/me` — Current user profile.
- `GET /api/users` — Admin user management.
- `PATCH /api/users/{id}/settings` — Modify user role/settings.

---

## ⚡ WebSocket Channel Specifications (`/ws/live`)

Subscribe to `ws://localhost:8000/ws/live` for multiplexed real-time event updates:

```json
{
  "event": "drone.telemetry.updated",
  "data": {
    "drone_id": "DRN-001",
    "battery": 87,
    "altitude": 45.2,
    "speed": 8.1,
    "heading": 142.0,
    "gps": {
      "latitude": 16.5070,
      "longitude": 80.6495
    }
  }
}
```

---

## 🔌 Frontend Swap Guide (Connecting Web/Mobile Dashboard)

To swap out mock services in your frontend:
1. In `js/apiService.js` (or Settings UI), toggle **API Mode** to **REST API Mode**.
2. Set backend endpoint URL to `http://localhost:8000/api`.
3. Mobile clients call `GET /api/dashboard/summary` on initial load for optimal battery & cellular data performance.
