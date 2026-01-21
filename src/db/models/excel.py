"""
Generated Excel model for MongoDB.
Stores metadata for generated Excel reports.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import Field, field_validator
from .base import BaseDBModel, PyObjectId


class GeneratedExcel(BaseDBModel):
    """
    Generated Excel report model.

    Fields:
        document_ids: List of source document IDs
        user_id: Reference to user who generated it
        claim_id: Claim identifier for grouping
        cloudinary_id: Cloudinary public_id
        excel_blob_url: Cloudinary secure URL
        file_size: File size in bytes
        generated_at: Generation timestamp
        gst_summary: GST calculation summary (spare parts, labour, total)
        filename: Original filename of generated Excel
    """

    document_ids: List[PyObjectId] = Field(default_factory=list, description="Source document IDs")
    user_id: PyObjectId = Field(..., description="Reference to user._id")
    claim_id: Optional[str] = Field(default=None, description="Claim identifier")
    cloudinary_id: str = Field(..., description="Cloudinary public_id")
    excel_blob_url: str = Field(..., description="Cloudinary secure URL")
    file_size: int = Field(..., ge=0, description="File size in bytes")
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    gst_summary: Optional[Dict[str, Any]] = Field(default=None, description="GST calculation summary")
    filename: Optional[str] = Field(default=None, description="Original filename")
    
    @field_validator('user_id', mode='before')
    @classmethod
    def validate_user_id(cls, v):
        """Ensure user_id is ObjectId."""
        from bson import ObjectId
        if isinstance(v, str):
            return ObjectId(v)
        return v
    
    @field_validator('document_ids', mode='before')
    @classmethod
    def validate_document_ids(cls, v):
        """Ensure all document_ids are ObjectId."""
        from bson import ObjectId
        if not v:
            return []
        return [ObjectId(doc_id) if isinstance(doc_id, str) else doc_id for doc_id in v]
    
    def add_document_id(self, doc_id: PyObjectId):
        """
        Add a document ID to the list.
        
        Args:
            doc_id: Document ObjectId
        """
        if doc_id not in self.document_ids:
            self.document_ids.append(doc_id)
            self.mark_updated()
    
    def get_file_size_mb(self) -> float:
        """
        Get file size in megabytes.
        
        Returns:
            File size in MB
        """
        return self.file_size / (1024 * 1024)
    
    def get_document_count(self) -> int:
        """
        Get number of source documents.
        
        Returns:
            Count of documents
        """
        return len(self.document_ids)
    
    class Config:
        json_schema_extra = {
            "example": {
                "document_ids": ["507f1f77bcf86cd799439011", "507f1f77bcf86cd799439012"],
                "user_id": "507f1f77bcf86cd799439013",
                "cloudinary_id": "insurance_claims/excels/report_123",
                "excel_blob_url": "https://res.cloudinary.com/.../report.xlsx",
                "file_size": 51200,
                "generated_at": "2026-01-07T12:00:00Z"
            }
        }
