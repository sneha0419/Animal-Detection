"""
WILDLIFE AI DRONE - Cloudinary Dynamic Asset Fetching Service
Performs Cloudinary API calls with connection config placeholders, robust error handling, and folder/tag filtering.
"""
import cloudinary
import cloudinary.api
from cloudinary.search import Search
from cloudinary.exceptions import Error as CloudinaryError

def configure_cloudinary():
    """
    Configures Cloudinary connection directly from environment / settings.
    Raises ValueError if Cloudinary credentials are missing.
    """
    from config import settings
    cloud_name = settings.CLOUDINARY_CLOUD_NAME
    api_key = settings.CLOUDINARY_API_KEY
    api_secret = settings.CLOUDINARY_API_SECRET

    if not (cloud_name and api_key and api_secret):
        raise ValueError("Cloudinary API credentials missing! Please configure CLOUDINARY_CLOUD_NAME, CLOUDINARY_API_KEY, and CLOUDINARY_API_SECRET in settings/.env.")

    cloudinary.config(
        cloud_name=cloud_name,
        api_key=api_key,
        api_secret=api_secret,
        secure=True
    )

def fetch_cloudinary_images(tag: str = None, folder: str = None) -> list:
    """
    Requests resources from Cloudinary, filtered optionally by tag or folder.
    Returns a list of dicts containing secure URLs and metadata.
    Uses real image classification via classify_image().
    """
    configure_cloudinary()
    from services.image_classifier import classify_image
    
    expression = "resource_type:image"
    if tag:
        expression += f" AND tags:{tag.strip()}"
    if folder:
        expression += f" AND folder:{folder.strip()}"
        
    try:
        print(f"[*] Contacting Cloudinary API: expressions = '{expression}'")
        search_query = Search().expression(expression).max_results(50)
        response = search_query.execute()
        
        # Fetch SQLite detection mapping to attach exact animal species name
        try:
            from database import get_db
            conn = get_db()
            cursor = conn.cursor()
            cursor.execute("SELECT d.image_url, s.common_name as animal FROM detections d JOIN species s ON d.species_id = s.id")
            db_animal_map = {row["image_url"]: row["animal"] for row in cursor.fetchall()}
            conn.close()
        except Exception:
            db_animal_map = {}

        resources = response.get("resources", [])
        image_urls = []
        for idx, res in enumerate(resources):
            secure_url = res.get("secure_url") or res.get("url")
            if secure_url:
                animal_name = db_animal_map.get(secure_url)
                if not animal_name:
                    res_class = classify_image(secure_url, public_id=res.get("public_id", ""))
                    animal_name = res_class["species_name"]

                image_urls.append({
                    "url": secure_url,
                    "public_id": res.get("public_id"),
                    "folder": res.get("folder") or res.get("asset_folder", "root"),
                    "format": res.get("format", "jpg").upper(),
                    "width": res.get("width", 0),
                    "height": res.get("height", 0),
                    "created_at": res.get("created_at", ""),
                    "animal": animal_name
                })
        return image_urls

    except CloudinaryError as ce:
        print(f"[ERROR] Cloudinary API Exception: {ce}")
        raise RuntimeError(f"Cloudinary API Error: {ce.message if hasattr(ce, 'message') else str(ce)}")
    except Exception as e:
        print(f"[ERROR] Network or connection error: {e}")
        raise RuntimeError(f"Network error or unable to reach Cloudinary servers: {str(e)}")

if __name__ == "__main__":
    # Test fetch script execution
    import sys
    print("Testing Cloudinary Fetch Service...")
    try:
        images = fetch_cloudinary_images(folder="animal_detections")
        print(f"Success! Fetched {len(images)} images.")
        for idx, img in enumerate(images[:3]):
            print(f"[{idx+1}] {img['url']} (Folder: {img['folder']})")
    except Exception as ex:
        print(f"Test failed: {ex}")
        sys.exit(1)
