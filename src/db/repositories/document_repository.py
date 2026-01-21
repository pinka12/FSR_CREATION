"""
Document repository for MongoDB operations.
Handles document metadata and queries.
"""

import logging
from typing import Optional, List, Dict, Any
from bson import ObjectId
from ..models.document import Document
from .base_repository import BaseRepository

logger = logging.getLogger("insurance_claim_processor")


class DocumentRepository(BaseRepository):
    """Repository for Document collection operations."""
    
    def __init__(self):
        super().__init__("documents", Document)
    
    def create_document(
        self,
        user_id: str,
        original_filename: str,
        file_type: str,
        cloudinary_id: str,
        blob_url: str,
        file_size: int,
        document_category: str,
        claim_id: Optional[str] = None,
        thumbnail_url: Optional[str] = None,
        structured_data: Optional[Dict[str, Any]] = None
    ) -> Optional[Document]:
        """
        Create new document record.
        
        Args:
            user_id: User ID
            original_filename: Original file name
            file_type: File MIME type or extension
            cloudinary_id: Cloudinary public_id
            blob_url: Cloudinary secure URL
            file_size: File size in bytes
            document_category: Document category
            claim_id: Optional claim identifier
            thumbnail_url: Optional thumbnail URL
            structured_data: Optional extracted data
        
        Returns:
            Created Document instance or None on failure
        """
        try:
            if not ObjectId.is_valid(user_id):
                raise ValueError(f"Invalid user_id: {user_id}")
            
            # Create document model
            document = Document(
                user_id=ObjectId(user_id),
                original_filename=original_filename,
                file_type=file_type,
                cloudinary_id=cloudinary_id,
                blob_url=blob_url,
                thumbnail_url=thumbnail_url,
                file_size=file_size,
                document_category=document_category,
                claim_id=claim_id,
                structured_data=structured_data
            )
            
            # Insert to database
            doc_id = self.create(document)
            
            if doc_id:
                document.id = doc_id
                logger.info(f"✓ Created document: {original_filename} (ID: {doc_id})")
                return document
            
            return None
            
        except Exception as e:
            logger.error(f"Error creating document: {e}", exc_info=True)
            return None
    
    def find_by_user_id(self, user_id: str, skip: int = 0, limit: int = 100) -> List[Document]:
        """
        Find all documents for a user.
        
        Args:
            user_id: User ID
            skip: Number to skip
            limit: Maximum number to return
        
        Returns:
            List of documents
        """
        if not ObjectId.is_valid(user_id):
            return []
        
        return self.find_many(
            {"user_id": ObjectId(user_id)},
            skip=skip,
            limit=limit,
            sort_by="uploaded_at",
            sort_order=-1
        )
    
    def find_by_claim_id(self, claim_id: str) -> List[Document]:
        """
        Find all documents for a claim.
        
        Args:
            claim_id: Claim identifier
        
        Returns:
            List of documents
        """
        return self.find_many(
            {"claim_id": claim_id},
            sort_by="uploaded_at",
            sort_order=-1
        )
    
    def find_by_category(
        self,
        user_id: str,
        category: str,
        skip: int = 0,
        limit: int = 100
    ) -> List[Document]:
        """
        Find documents by category for a user.
        
        Args:
            user_id: User ID
            category: Document category
            skip: Number to skip
            limit: Maximum number to return
        
        Returns:
            List of documents
        """
        if not ObjectId.is_valid(user_id):
            return []
        
        return self.find_many(
            {"user_id": ObjectId(user_id), "document_category": category.upper()},
            skip=skip,
            limit=limit,
            sort_by="uploaded_at",
            sort_order=-1
        )
    
    def update_structured_data(self, doc_id: str, structured_data: Dict[str, Any]) -> bool:
        """
        Update extracted structured data.
        
        Args:
            doc_id: Document ID
            structured_data: Extracted data
        
        Returns:
            True if updated, False otherwise
        """
        return self.update_by_id(doc_id, {"structured_data": structured_data})
    
    def count_by_user(self, user_id: str) -> int:
        """
        Count documents for a user.
        
        Args:
            user_id: User ID
        
        Returns:
            Document count
        """
        if not ObjectId.is_valid(user_id):
            return 0
        
        return self.count({"user_id": ObjectId(user_id)})
    
    def count_by_category(self, user_id: str, category: str) -> int:
        """
        Count documents by category for a user.
        
        Args:
            user_id: User ID
            category: Document category
        
        Returns:
            Document count
        """
        if not ObjectId.is_valid(user_id):
            return 0
        
        return self.count({
            "user_id": ObjectId(user_id),
            "document_category": category.upper()
        })

    def find_by_user_claim_filename(self, user_id: str, claim_id: Optional[str], original_filename: str) -> Optional[Document]:
        """
        Find a single document by user, claim, and original filename.

        Args:
            user_id: User ID
            claim_id: Claim identifier (optional)
            original_filename: Original file name

        Returns:
            Document instance or None
        """
        if not ObjectId.is_valid(user_id):
            return None
        query: Dict[str, Any] = {
            "user_id": ObjectId(user_id),
            "original_filename": original_filename
        }
        if claim_id:
            query["claim_id"] = claim_id
        return self.find_one(query)
    
    def delete_by_user_id(self, user_id: str) -> int:
        """
        Delete all documents for a user (hard delete for testing).
        
        Args:
            user_id: User ID
        
        Returns:
            Number of documents deleted
        """
        if not ObjectId.is_valid(user_id):
            return 0
        
        try:
            result = self.collection.delete_many({"user_id": ObjectId(user_id)})
            logger.info(f"Deleted {result.deleted_count} documents for user {user_id}")
            return result.deleted_count
        except Exception as e:
            logger.error(f"Error deleting documents for user: {e}", exc_info=True)
            return 0
    
    def get_user_statistics(self, user_id: str) -> Dict[str, Any]:
        """
        Get statistics for a user's documents.
        
        Args:
            user_id: User ID
        
        Returns:
            Statistics dictionary
        """
        if not ObjectId.is_valid(user_id):
            return {}
        
        try:
            pipeline = [
                {"$match": {"user_id": ObjectId(user_id), "is_deleted": False}},
                {
                    "$group": {
                        "_id": "$document_category",
                        "count": {"$sum": 1},
                        "total_size": {"$sum": "$file_size"}
                    }
                }
            ]
            
            results = list(self.collection.aggregate(pipeline))
            
            stats = {
                "total_documents": sum(r["count"] for r in results),
                "total_size_bytes": sum(r["total_size"] for r in results),
                "by_category": {r["_id"]: r["count"] for r in results}
            }
            
            return stats
            
        except Exception as e:
            logger.error(f"Error getting user statistics: {e}", exc_info=True)
            return {}
