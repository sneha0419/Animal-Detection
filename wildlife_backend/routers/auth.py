"""
Authentication & User Management REST Router (Standard Pure-Python JWT implementation)
"""
import hashlib
import hmac
import json
import base64
import time
from datetime import datetime, timedelta
from fastapi import APIRouter, HTTPException, Depends, Header
from typing import Optional, List
from database import get_db, dict_from_row, dicts_from_rows
from config import settings
from models.auth import (
    LoginRequest, TokenResponse, RefreshTokenRequest, UserProfile, UserSettingsPatch
)

router = APIRouter(tags=["Authentication & Users"])

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode('utf-8')).hexdigest()

def base64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b'=').decode('utf-8')

def base64url_decode(data: str) -> bytes:
    padding = '=' * (4 - (len(data) % 4))
    return base64.urlsafe_b64decode(data + padding)

def encode_jwt(payload: dict, secret: str, expires_seconds: int) -> str:
    header = {"alg": "HS256", "typ": "JWT"}
    payload_copy = payload.copy()
    payload_copy["exp"] = int(time.time()) + expires_seconds
    
    header_b64 = base64url_encode(json.dumps(header).encode('utf-8'))
    payload_b64 = base64url_encode(json.dumps(payload_copy).encode('utf-8'))
    
    signing_input = f"{header_b64}.{payload_b64}".encode('utf-8')
    signature = hmac.new(secret.encode('utf-8'), signing_input, hashlib.sha256).digest()
    signature_b64 = base64url_encode(signature)
    
    return f"{header_b64}.{payload_b64}.{signature_b64}"

def decode_jwt(token: str, secret: str) -> dict:
    parts = token.split(".")
    if len(parts) != 3:
        raise HTTPException(status_code=401, detail="Invalid token format")
    
    header_b64, payload_b64, signature_b64 = parts
    signing_input = f"{header_b64}.{payload_b64}".encode('utf-8')
    expected_sig = base64url_encode(hmac.new(secret.encode('utf-8'), signing_input, hashlib.sha256).digest())
    
    if not hmac.compare_digest(signature_b64, expected_sig):
        raise HTTPException(status_code=401, detail="Invalid token signature")
    
    payload = json.loads(base64url_decode(payload_b64).decode('utf-8'))
    if payload.get("exp", 0) < time.time():
        raise HTTPException(status_code=401, detail="Token has expired")
    
    return payload

def get_current_user_from_header(authorization: Optional[str] = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        # Default fallback Admin user for prototype API calls
        return {"id": "USR-001", "name": "Admin Officer", "email": "admin@wildlife.ai", "role": "ADMIN", "created_at": "2026-08-10 09:00:00"}
    
    token = authorization.split(" ")[1]
    payload = decode_jwt(token, settings.JWT_SECRET)
    if payload.get("type") != "access":
        raise HTTPException(status_code=401, detail="Invalid token type")
    
    user_id = payload.get("sub")
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, email, role, created_at FROM users WHERE id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=401, detail="User not found")
    return dict_from_row(row)

@router.post("/auth/login", response_model=TokenResponse)
def login(req: LoginRequest):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE email = ?", (req.email,))
    user = cursor.fetchone()
    conn.close()

    if not user or user["password_hash"] != hash_password(req.password):
        raise HTTPException(status_code=401, detail="Invalid email credentials or password")

    access_token = encode_jwt({"sub": user["id"], "role": user["role"], "type": "access"}, settings.JWT_SECRET, settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60)
    refresh_token = encode_jwt({"sub": user["id"], "type": "refresh"}, settings.JWT_SECRET, settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400)

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "user_id": user["id"],
        "role": user["role"]
    }

@router.post("/auth/refresh", response_model=TokenResponse)
def refresh_token(req: RefreshTokenRequest):
    payload = decode_jwt(req.refresh_token, settings.JWT_SECRET)
    if payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid token type")
    
    user_id = payload.get("sub")
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, role FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    conn.close()

    if not user:
        raise HTTPException(status_code=401, detail="User no longer exists")

    new_access = encode_jwt({"sub": user["id"], "role": user["role"], "type": "access"}, settings.JWT_SECRET, settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60)
    new_refresh = encode_jwt({"sub": user["id"], "type": "refresh"}, settings.JWT_SECRET, settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400)

    return {
        "access_token": new_access,
        "refresh_token": new_refresh,
        "token_type": "bearer",
        "user_id": user["id"],
        "role": user["role"]
    }

@router.get("/auth/me", response_model=UserProfile)
def get_current_user_profile(user: dict = Depends(get_current_user_from_header)):
    return user

@router.get("/users", response_model=List[UserProfile])
def get_all_users(user: dict = Depends(get_current_user_from_header)):
    if user["role"] != "ADMIN":
        raise HTTPException(status_code=403, detail="Forbidden: ADMIN role required")
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, email, role, created_at FROM users ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()
    return dicts_from_rows(rows)

@router.patch("/users/{id}/settings", response_model=UserProfile)
def update_user_settings(id: str, patch: UserSettingsPatch, user: dict = Depends(get_current_user_from_header)):
    if user["role"] != "ADMIN" and user["id"] != id:
        raise HTTPException(status_code=403, detail="Forbidden: Cannot edit other users")

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, email, role, created_at FROM users WHERE id = ?", (id,))
    target = cursor.fetchone()
    if not target:
        conn.close()
        raise HTTPException(status_code=404, detail=f"User {id} not found")

    t_dict = dict(target)
    new_name = patch.name or t_dict["name"]
    new_email = patch.email or t_dict["email"]
    new_role = patch.role or t_dict["role"]

    cursor.execute("UPDATE users SET name = ?, email = ?, role = ? WHERE id = ?", (new_name, new_email, new_role, id))
    conn.commit()

    cursor.execute("SELECT id, name, email, role, created_at FROM users WHERE id = ?", (id,))
    updated_user = dict_from_row(cursor.fetchone())
    conn.close()

    return updated_user
