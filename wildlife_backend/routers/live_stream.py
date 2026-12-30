"""
Live Camera Stream Configuration Router
"""
from fastapi import APIRouter

router = APIRouter(prefix="/live-stream", tags=["Live Camera Stream"])

@router.get("")
def get_live_stream_config():
    return {
        "drone_id": "DRN-001",
        "stream_type": "HLS",
        "primary_stream_url": "https://stream.wildlife.ai/live/drn-001/index.m3u8",
        "flir_thermal_stream_url": "https://stream.wildlife.ai/live/drn-001-thermal/index.m3u8",
        "webrtc_signaling_url": "wss://stream.wildlife.ai/webrtc/drn-001",
        "resolution": "1080p",
        "fps": 60,
        "auth_token": "STREAM_TOKEN_SECURE_99182",
        "status": "LIVE"
    }
