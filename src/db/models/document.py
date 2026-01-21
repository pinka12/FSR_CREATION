"""
Document model for MongoDB.
Stores document metadata and links to Cloudinary storage.
"""

from typing import Optional, Dict, Any
from datetime import datetime
from pydantic import Field, field_validator
from .base import BaseDBModel, PyObjectId


class Document(BaseDBModel):
    """
    Document model with Cloudinary integration.
    
    Fields:
        user_id: Reference to owner
        original_filename: Original uploaded filename
        file_type: MIME type or extension
        cloudinary_id: Cloudinary public_id for deletion
        blob_url: Secure Cloudinary URL
        thumbnail_url: Optional thumbnail URL
        file_size: File size in bytes
        document_category: Category (CLAIM_FORM, RC, etc.)
        claim_id: Optional claim grouping
        structured_data: Extracted JSON data
        uploaded_at: Upload timestamp
    """
    
    user_id: PyObjectId = Field(..., description="Reference to user._id")
    original_filename: str = Field(..., description="Original file name")
    file_type: str = Field(..., description="File type (pdf, image/png, etc.)")
    cloudinary_id: str = Field(..., description="Cloudinary public_id")
    blob_url: str = Field(..., description="Cloudinary secure URL")
    thumbnail_url: Optional[str] = Field(default=None, description="Thumbnail URL")
    file_size: int = Field(..., ge=0, description="File size in bytes")
    document_category: str = Field(..., description="Document category")
    claim_id: Optional[str] = Field(default=None, description="Claim identifier")
    structured_data: Optional[Dict[str, Any]] = Field(default=None, description="Extracted data")
    uploaded_at: datetime = Field(default_factory=datetime.utcnow)
    
    @field_validator('user_id', mode='before')
    @classmethod
    def validate_user_id(cls, v):
        """Ensure user_id is ObjectId."""
        from bson import ObjectId
        if isinstance(v, str):
            return ObjectId(v)
        return v
    
    @field_validator('file_type')
    @classmethod
    def normalize_file_type(cls, v: str) -> str:
        """Normalize file type to lowercase."""
        return v.lower().strip()
    
    @field_validator('document_category')
    @classmethod
    def normalize_category(cls, v: str) -> str:
        """Normalize category to uppercase."""
        return v.upper().strip()
    
    def update_structured_data(self, data: Dict[str, Any]):
        """
        Update extracted structured data.
        
        Args:
            data: Extracted data dictionary
        """
        self.structured_data = data
        self.mark_updated()
    
    def get_file_size_mb(self) -> float:
        """
        Get file size in megabytes.
        
        Returns:
            File size in MB
        """
        return self.file_size / (1024 * 1024)
    
    def is_image(self) -> bool:
        """
        Check if document is an image.
        
        Returns:
            True if image, False otherwise
        """
        image_types = ['image/png', 'image/jpeg', 'image/jpg', 'png', 'jpeg', 'jpg']
        return self.file_type.lower() in image_types
    
    def is_pdf(self) -> bool:
        """
        Check if document is a PDF.
        
        Returns:
            True if PDF, False otherwise
        """
        return self.file_type.lower() in ['application/pdf', 'pdf']
    
    class Config:
        json_schema_extra = {
            "example": {
                "user_id": "507f1f77bcf86cd799439011",
                "original_filename": "claim_form.pdf",
                "file_type": "application/pdf",
                "cloudinary_id": "insurance_claims/documents/abc123",
                "blob_url": "https://res.cloudinary.com/...",
                "thumbnail_url": "https://res.cloudinary.com/.../thumb",
                "file_size": 245760,
                "document_category": "CLAIM_FORM",
                "claim_id": "CLM-2026-001",
                "structured_data": {"field": "value"},
                "uploaded_at": "2026-01-07T12:00:00Z"
            }
        }
