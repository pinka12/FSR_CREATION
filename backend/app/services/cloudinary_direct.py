import cloudinary
import cloudinary.utils
from typing import Dict, Any
from app.core.config import settings
from src.db.config import CloudinaryConfig


def get_upload_signature(params: Dict[str, Any]) -> Dict[str, Any]:
    if not CloudinaryConfig.is_configured():
        raise ValueError("Cloudinary not configured")

    cloudinary.config(
        cloud_name=CloudinaryConfig.CLOUDINARY_CLOUD_NAME,
        api_key=CloudinaryConfig.CLOUDINARY_API_KEY,
        api_secret=CloudinaryConfig.CLOUDINARY_API_SECRET,
        secure=True
    )

    signature = cloudinary.utils.api_sign_request(params, CloudinaryConfig.CLOUDINARY_API_SECRET)

    return {
        "signature": signature,
        "timestamp": params.get("timestamp"),
        "api_key": CloudinaryConfig.CLOUDINARY_API_KEY,
        "cloud_name": CloudinaryConfig.CLOUDINARY_CLOUD_NAME,
        "folder": params.get("folder")
    }