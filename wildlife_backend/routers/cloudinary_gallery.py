"""
WILDLIFE AI DRONE - Cloudinary Gallery HTML Router
Serves the rendered HTML gallery interface, querying Cloudinary through the fetch service.
"""
import os
from fastapi import APIRouter, Request, Query
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from services.cloudinary_fetch import fetch_cloudinary_images

router = APIRouter(tags=["Cloudinary Gallery"])

# Setup Jinja2 templates
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
templates_path = os.path.join(BASE_DIR, "templates")
templates = Jinja2Templates(directory=templates_path)

@router.get("/gallery", response_class=HTMLResponse)
def view_gallery(
    request: Request,
    folder: str = Query(None, description="Cloudinary folder filter"),
    tag: str = Query(None, description="Cloudinary tag filter")
):
    """
    Server-rendered page displaying Cloudinary gallery images.
    """
    # Default to 'animal_detections' for a populated initial view
    if folder is None and tag is None:
        folder = "animal_detections"
        
    images = []
    error = None
    
    try:
        images = fetch_cloudinary_images(tag=tag, folder=folder)
    except Exception as e:
        error = str(e)
        
    return templates.TemplateResponse(
        request=request,
        name="gallery.html",
        context={
            "images": images,
            "error": error,
            "current_folder": folder,
            "current_tag": tag
        }
    )
