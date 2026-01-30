"""
Excel repository for MongoDB operations.
Handles generated Excel report metadata.
"""

import logging
from typing import Optional, List, Dict, Any
from bson import ObjectId
from ..models.excel import GeneratedExcel
from .base_repository import BaseRepository

logger = logging.getLogger("insurance_claim_processor")


class ExcelRepository(BaseRepository):
    """Repository for GeneratedExcel collection operations."""
    
    def __init__(self):
        super().__init__("generated_excels", GeneratedExcel)
    
    def create_excel(
        self,
        user_id: str,
        document_ids: List[str],
        cloudinary_id: str,
        excel_blob_url: str,
        file_size: int,
        claim_id: Optional[str] = None,
        gst_summary: Optional[Dict[str, Any]] = None,
        filename: Optional[str] = None
    ) -> Optional[GeneratedExcel]:
        """
        Create new generated Excel record.

        Args:
            user_id: User ID
            document_ids: List of source document IDs
            cloudinary_id: Cloudinary public_id
            excel_blob_url: Cloudinary secure URL
            file_size: File size in bytes
            claim_id: Optional claim identifier
            gst_summary: Optional GST calculation summary
            filename: Optional original filename

        Returns:
            Created GeneratedExcel instance or None on failure
        """
        try:
            if not ObjectId.is_valid(user_id):
                raise ValueError(f"Invalid user_id: {user_id}")

            # Validate document IDs
            valid_doc_ids = []
            for doc_id in document_ids:
                if ObjectId.is_valid(doc_id):
                    valid_doc_ids.append(ObjectId(doc_id))
                else:
                    logger.warning(f"Invalid document_id skipped: {doc_id}")

            # Create excel model
            excel = GeneratedExcel(
                user_id=ObjectId(user_id),
                document_ids=valid_doc_ids,
                cloudinary_id=cloudinary_id,
                excel_blob_url=excel_blob_url,
                file_size=file_size,
                claim_id=claim_id,
                gst_summary=gst_summary,
                filename=filename
            )

            # Insert to database
            excel_id = self.create(excel)

            if excel_id:
                excel.id = excel_id
                logger.info(f"✓ Created Excel record (ID: {excel_id}, {len(valid_doc_ids)} docs, claim: {claim_id})")
                return excel

            return None

        except Exception as e:
            logger.error(f"Error creating Excel record: {e}", exc_info=True)
            return None
    
    def find_by_user_id(self, user_id: str, skip: int = 0, limit: int = 100) -> List[GeneratedExcel]:
        """
        Find all Excel reports for a user.
        
        Args:
            user_id: User ID
            skip: Number to skip
            limit: Maximum number to return
        
        Returns:
            List of Excel reports
        """
        if not ObjectId.is_valid(user_id):
            return []
        
        return self.find_many(
            {"user_id": ObjectId(user_id)},
            skip=skip,
            limit=limit,
            sort_by="generated_at",
            sort_order=-1
        )
    
    def find_by_document_id(self, document_id: str) -> List[GeneratedExcel]:
        """
        Find Excel reports that include a specific document.
        
        Args:
            document_id: Document ID
        
        Returns:
            List of Excel reports
        """
        if not ObjectId.is_valid(document_id):
            return []
        
        return self.find_many(
            {"document_ids": ObjectId(document_id)},
            sort_by="generated_at",
            sort_order=-1
        )
    
    def count_by_user(self, user_id: str) -> int:
        """
        Count Excel reports for a user.
        
        Args:
            user_id: User ID
        
        Returns:
            Excel report count
        """
        if not ObjectId.is_valid(user_id):
            return 0
        
        return self.count({"user_id": ObjectId(user_id)})
    
    def get_latest_for_user(self, user_id: str) -> Optional[GeneratedExcel]:
        """
        Get the latest Excel report for a user.
        
        Args:
            user_id: User ID
        
        Returns:
            Latest GeneratedExcel or None
        """
        if not ObjectId.is_valid(user_id):
            return None
        
        results = self.find_many(
            {"user_id": ObjectId(user_id)},
            limit=1,
            sort_by="generated_at",
            sort_order=-1
        )
        
        return results[0] if results else None
