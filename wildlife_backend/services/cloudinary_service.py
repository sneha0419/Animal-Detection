"""
WILDLIFE AI DRONE - Cloudinary Media Upload Service
Integrates Cloudinary CDN for image/video upload while preserving SQLite for metadata.
"""
import os
import uuid
import cloudinary
import cloudinary.uploader
from config import settings

def is_cloudinary_configured() -> bool:
    return bool(
        settings.CLOUDINARY_CLOUD_NAME and 
        settings.CLOUDINARY_API_KEY and 
        settings.CLOUDINARY_API_SECRET
    )

if is_cloudinary_configured():
    cloudinary.config(
        cloud_name=settings.CLOUDINARY_CLOUD_NAME,
        api_key=settings.CLOUDINARY_API_KEY,
        api_secret=settings.CLOUDINARY_API_SECRET,
        secure=True
    )

def upload_detection_image(file_input, filename: str = "detection.png") -> dict:
    """
    Uploads image to Cloudinary if credentials exist.
    Returns dict with 'url' and full 'public_id' (including folder prefix).
    """
    if is_cloudinary_configured():
        try:
            result = cloudinary.uploader.upload(
                file_input,
                folder="wildlife_drone/detections",
                resource_type="image",
                public_id=f"det_{uuid.uuid4().hex[:8]}"
            )
            return {
                "url": result.get("secure_url"),
                "public_id": result.get("public_id") # e.g. "wildlife_drone/detections/det_a1b2c3d4"
            }
        except Exception as e:
            print(f"Cloudinary upload warning: {e}. Falling back to local storage.")

    # Local fallback storage
    os.makedirs(settings.MEDIA_DIR, exist_ok=True)
    local_filename = f"det_{uuid.uuid4().hex[:8]}_{filename}"
    file_path = os.path.join(settings.MEDIA_DIR, local_filename)

    if hasattr(file_input, "read"):
        contents = file_input.read()
        with open(file_path, "wb") as f:
            f.write(contents)
    elif isinstance(file_input, str) and os.path.exists(file_input):
        import shutil
        shutil.copy(file_input, file_path)

    return {
        "url": f"/media/{local_filename}",
        "public_id": local_filename
    }

def delete_cloudinary_asset(public_id: str) -> bool:
    """
    Deletes an asset from Cloudinary CDN using stored full public_id (including folder).
    """
    if is_cloudinary_configured() and public_id:
        try:
            res = cloudinary.uploader.destroy(public_id, resource_type="image", invalidate=True)
            print(f"Cloudinary destroy result for '{public_id}': {res}")
            if res.get("result") == "not_found" and "/" not in public_id:
                # Try known folders if public_id is un-prefixed
                cloudinary.uploader.destroy(f"wildlife_drone/detections/{public_id}", resource_type="image", invalidate=True)
                cloudinary.uploader.destroy(f"animal_detections/{public_id}", resource_type="image", invalidate=True)
            return res.get("result") in ["ok", "not_found"]
        except Exception as e:
            print(f"Cloudinary deletion warning for '{public_id}': {e}")
    return False
