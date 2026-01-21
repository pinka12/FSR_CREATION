"""
Cloudinary service for file uploads and management.
Handles document and Excel file storage in the cloud.
"""

import logging
import os
from typing import Optional, Dict, Any, Tuple
import cloudinary
import cloudinary.uploader
import cloudinary.api
from ..config import CloudinaryConfig

logger = logging.getLogger("insurance_claim_processor")


class CloudinaryService:
    """
    Service for managing files in Cloudinary.
    Handles uploads, deletions, and URL generation.
    """
    
    def __init__(self):
        """Initialize Cloudinary configuration."""
        self._configure()
    
    def _configure(self):
        """Configure Cloudinary with credentials."""
        if not CloudinaryConfig.is_configured():
            logger.warning("Cloudinary is not configured. File uploads will fail.")
            return
        
        cloudinary.config(
            cloud_name=CloudinaryConfig.CLOUDINARY_CLOUD_NAME,
            api_key=CloudinaryConfig.CLOUDINARY_API_KEY,
            api_secret=CloudinaryConfig.CLOUDINARY_API_SECRET,
            secure=True
        )
        
        logger.info("✓ Cloudinary configured")
    
    def upload_document(
        self,
        file_path: str,
        original_filename: str,
        folder: Optional[str] = None,
        generate_thumbnail: bool = True
    ) -> Optional[Dict[str, Any]]:
        """
        Upload document to Cloudinary.
        
        Args:
            file_path: Path to file to upload
            original_filename: Original filename
            folder: Optional subfolder in Cloudinary
            generate_thumbnail: Whether to generate thumbnail for images
        
        Returns:
            Dictionary with upload results or None on failure
            {
                'cloudinary_id': str,
                'blob_url': str,
                'thumbnail_url': str (optional),
                'file_size': int,
                'format': str
            }
        """
        try:
            if not CloudinaryConfig.is_configured():
                raise ValueError("Cloudinary is not configured")
            
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"File not found: {file_path}")
            
            # Check file size
            file_size = os.path.getsize(file_path)
            if file_size > CloudinaryConfig.CLOUDINARY_MAX_FILE_SIZE:
                raise ValueError(
                    f"File too large: {file_size} bytes "
                    f"(max: {CloudinaryConfig.CLOUDINARY_MAX_FILE_SIZE} bytes)"
                )
            
            # Determine folder
            upload_folder = folder or CloudinaryConfig.CLOUDINARY_DOCUMENTS_FOLDER
            
            # Prepare upload options
            upload_options = {
                "folder": upload_folder,
                "resource_type": "auto",  # Auto-detect (image, video, raw)
                "use_filename": True,
                "unique_filename": True,
                "overwrite": False
            }
            
            # Add transformation for images
            file_ext = os.path.splitext(file_path)[1].lower()
            if file_ext in ['.png', '.jpg', '.jpeg', '.gif']:
                upload_options["resource_type"] = "image"
                if generate_thumbnail:
                    upload_options["eager"] = [
                        {"width": 300, "height": 300, "crop": "limit"}
                    ]
            
            logger.info(f"Uploading to Cloudinary: {original_filename}")
            
            # Upload file
            result = cloudinary.uploader.upload(file_path, **upload_options)
            
            # Extract results
            response = {
                "cloudinary_id": result.get("public_id"),
                "blob_url": result.get("secure_url"),
                "file_size": result.get("bytes", file_size),
                "format": result.get("format"),
                "resource_type": result.get("resource_type")
            }
            
            # Add thumbnail URL if available
            if generate_thumbnail and "eager" in result and result["eager"]:
                response["thumbnail_url"] = result["eager"][0].get("secure_url")
            
            logger.info(f"✓ Uploaded to Cloudinary: {response['cloudinary_id']}")
            return response
            
        except cloudinary.exceptions.Error as e:
            logger.error(f"Cloudinary upload error: {e}", exc_info=True)
            return None
        except Exception as e:
            logger.error(f"Error uploading file: {e}", exc_info=True)
            return None
    
    def upload_excel(self, file_path: str, original_filename: str) -> Optional[Dict[str, Any]]:
        """
        Upload Excel file to Cloudinary.
        
        Args:
            file_path: Path to Excel file
            original_filename: Original filename
        
        Returns:
            Upload results dictionary or None on failure
        """
        return self.upload_document(
            file_path=file_path,
            original_filename=original_filename,
            folder=CloudinaryConfig.CLOUDINARY_EXCELS_FOLDER,
            generate_thumbnail=False
        )
    
    def delete_file(self, cloudinary_id: str, resource_type: str = "image") -> bool:
        """
        Delete file from Cloudinary.
        
        Args:
            cloudinary_id: Cloudinary public_id
            resource_type: Type of resource ('image', 'video', 'raw')
        
        Returns:
            True if deleted, False otherwise
        """
        try:
            if not CloudinaryConfig.is_configured():
                raise ValueError("Cloudinary is not configured")
            
            logger.info(f"Deleting from Cloudinary: {cloudinary_id}")
            
            result = cloudinary.uploader.destroy(
                cloudinary_id,
                resource_type=resource_type
            )
            
            if result.get("result") == "ok":
                logger.info(f"✓ Deleted from Cloudinary: {cloudinary_id}")
                return True
            else:
                logger.warning(f"Failed to delete from Cloudinary: {cloudinary_id} - {result}")
                return False
            
        except cloudinary.exceptions.Error as e:
            logger.error(f"Cloudinary delete error: {e}", exc_info=True)
            return False
        except Exception as e:
            logger.error(f"Error deleting file: {e}", exc_info=True)
            return False
    
    def get_file_info(self, cloudinary_id: str, resource_type: str = "image") -> Optional[Dict[str, Any]]:
        """
        Get file information from Cloudinary.
        
        Args:
            cloudinary_id: Cloudinary public_id
            resource_type: Type of resource
        
        Returns:
            File information dictionary or None
        """
        try:
            if not CloudinaryConfig.is_configured():
                raise ValueError("Cloudinary is not configured")
            
            result = cloudinary.api.resource(
                cloudinary_id,
                resource_type=resource_type
            )
            
            return {
                "cloudinary_id": result.get("public_id"),
                "blob_url": result.get("secure_url"),
                "file_size": result.get("bytes"),
                "format": result.get("format"),
                "created_at": result.get("created_at")
            }
            
        except cloudinary.exceptions.Error as e:
            logger.error(f"Cloudinary API error: {e}", exc_info=True)
            return None
        except Exception as e:
            logger.error(f"Error getting file info: {e}", exc_info=True)
            return None
    
    def generate_signed_url(
        self,
        cloudinary_id: str,
        expiration_seconds: int = 3600
    ) -> Optional[str]:
        """
        Generate a signed URL with expiration.
        
        Args:
            cloudinary_id: Cloudinary public_id
            expiration_seconds: URL expiration time in seconds (default: 1 hour)
        
        Returns:
            Signed URL or None
        """
        try:
            if not CloudinaryConfig.is_configured():
                raise ValueError("Cloudinary is not configured")
            
            import time
            expiration_timestamp = int(time.time()) + expiration_seconds
            
            url = cloudinary.utils.cloudinary_url(
                cloudinary_id,
                sign_url=True,
                type="authenticated",
                expires_at=expiration_timestamp
            )[0]
            
            return url
            
        except Exception as e:
            logger.error(f"Error generating signed URL: {e}", exc_info=True)
            return None
    
    def validate_file(self, file_path: str) -> Tuple[bool, Optional[str]]:
        """
        Validate file before upload.
        
        Args:
            file_path: Path to file
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not os.path.exists(file_path):
            return False, "File not found"
        
        # Check file size
        file_size = os.path.getsize(file_path)
        if file_size > CloudinaryConfig.CLOUDINARY_MAX_FILE_SIZE:
            max_mb = CloudinaryConfig.CLOUDINARY_MAX_FILE_SIZE / (1024 * 1024)
            return False, f"File too large (max: {max_mb:.2f} MB)"
        
        # Check file format
        file_ext = os.path.splitext(file_path)[1].lower().replace('.', '')
        if file_ext not in CloudinaryConfig.CLOUDINARY_ALLOWED_FORMATS:
            return False, f"File format not allowed: {file_ext}"
        
        return True, None
    
    @staticmethod
    def is_configured() -> bool:
        """Check if Cloudinary is configured."""
        return CloudinaryConfig.is_configured()
