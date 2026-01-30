"""
Unified storage service layer.
Provides a single interface for document and Excel storage operations.
Combines Cloudinary uploads with MongoDB metadata storage.
"""

import logging
import os
from typing import Optional, Dict, Any, List
from .cloudinary_service import CloudinaryService
from ..repositories import DocumentRepository, ExcelRepository

logger = logging.getLogger("insurance_claim_processor")


class StorageService:
    """
    Unified storage service combining Cloudinary and MongoDB.
    Handles complete upload workflow: upload to Cloudinary + save metadata to MongoDB.
    """
    
    def __init__(self):
        """Initialize storage service with repositories."""
        self.cloudinary = CloudinaryService()
        self.document_repo = DocumentRepository()
        self.excel_repo = ExcelRepository()
    
    def upload_document(
        self,
        file_path: str,
        user_id: str,
        document_category: str,
        claim_id: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Upload document: Cloudinary + MongoDB metadata.
        
        Args:
            file_path: Path to file
            user_id: User ID who owns the document
            document_category: Category (CLAIM_FORM, RC, etc.)
        
        Returns:
            Dictionary with document data or None on failure
            {
                'document_id': str,
                'cloudinary_id': str,
                'blob_url': str,
                'thumbnail_url': str (optional),
                'file_size': int
            }
        """
        try:
            # Validate file
            is_valid, error_msg = self.cloudinary.validate_file(file_path)
            if not is_valid:
                logger.error(f"File validation failed: {error_msg}")
                return None
            
            original_filename = os.path.basename(file_path)
            file_ext = os.path.splitext(file_path)[1].lower()
            
            logger.info(f"Uploading document: {original_filename} for user {user_id}")
            
            # Step 1: Upload to Cloudinary
            cloudinary_result = self.cloudinary.upload_document(
                file_path=file_path,
                original_filename=original_filename,
                generate_thumbnail=file_ext in ['.png', '.jpg', '.jpeg']
            )
            
            if not cloudinary_result:
                logger.error("Cloudinary upload failed")
                return None
            
            # Step 2: Save metadata to MongoDB
            document = self.document_repo.create_document(
                user_id=user_id,
                original_filename=original_filename,
                file_type=cloudinary_result.get('format', file_ext.replace('.', '')),
                cloudinary_id=cloudinary_result['cloudinary_id'],
                blob_url=cloudinary_result['blob_url'],
                file_size=cloudinary_result['file_size'],
                document_category=document_category,
                claim_id=claim_id,
                thumbnail_url=cloudinary_result.get('thumbnail_url')
            )
            
            if not document:
                logger.error("Failed to save document metadata")
                # Cleanup: delete from Cloudinary
                self.cloudinary.delete_file(cloudinary_result['cloudinary_id'])
                return None
            
            logger.info(f"✓ Document uploaded successfully: {document.id}")
            
            return {
                'document_id': str(document.id),
                'cloudinary_id': document.cloudinary_id,
                'blob_url': document.blob_url,
                'thumbnail_url': document.thumbnail_url,
                'file_size': document.file_size,
                'document_category': document.document_category
            }
            
        except Exception as e:
            logger.error(f"Error uploading document: {e}", exc_info=True)
            return None
    
    def delete_document(self, document_id: str) -> bool:
        """
        Delete document: Remove from Cloudinary + soft delete in MongoDB.
        
        Args:
            document_id: Document ID
        
        Returns:
            True if deleted, False otherwise
        """
        try:
            # Get document metadata
            document = self.document_repo.find_by_id(document_id)
            if not document:
                logger.warning(f"Document not found: {document_id}")
                return False
            
            logger.info(f"Deleting document: {document_id}")
            
            # Step 1: Delete from Cloudinary
            cloudinary_deleted = self.cloudinary.delete_file(
                document.cloudinary_id,
                resource_type=document.resource_type if hasattr(document, 'resource_type') else 'image'
            )
            
            if not cloudinary_deleted:
                logger.warning(f"Failed to delete from Cloudinary: {document.cloudinary_id}")
            
            # Step 2: Soft delete in MongoDB
            mongo_deleted = self.document_repo.soft_delete_by_id(document_id)
            
            if mongo_deleted:
                logger.info(f"✓ Document deleted: {document_id}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error deleting document: {e}", exc_info=True)
            return False
    
    def upload_excel(
        self,
        file_path: str,
        user_id: str,
        document_ids: List[str]
    ) -> Optional[Dict[str, Any]]:
        """
        Upload Excel file: Cloudinary + MongoDB metadata.
        
        Args:
            file_path: Path to Excel file
            user_id: User ID
            document_ids: List of source document IDs
        
        Returns:
            Dictionary with Excel data or None on failure
        """
        try:
            original_filename = os.path.basename(file_path)
            
            logger.info(f"Uploading Excel: {original_filename} for user {user_id}")
            
            # Step 1: Upload to Cloudinary
            cloudinary_result = self.cloudinary.upload_excel(
                file_path=file_path,
                original_filename=original_filename
            )
            
            if not cloudinary_result:
                logger.error("Cloudinary upload failed")
                return None
            
            # Step 2: Save metadata to MongoDB
            excel = self.excel_repo.create_excel(
                user_id=user_id,
                document_ids=document_ids,
                cloudinary_id=cloudinary_result['cloudinary_id'],
                excel_blob_url=cloudinary_result['blob_url'],
                file_size=cloudinary_result['file_size']
            )
            
            if not excel:
                logger.error("Failed to save Excel metadata")
                # Cleanup: delete from Cloudinary
                self.cloudinary.delete_file(cloudinary_result['cloudinary_id'], resource_type='raw')
                return None
            
            logger.info(f"✓ Excel uploaded successfully: {excel.id}")
            
            return {
                'excel_id': str(excel.id),
                'cloudinary_id': excel.cloudinary_id,
                'blob_url': excel.excel_blob_url,
                'file_size': excel.file_size,
                'document_count': len(document_ids)
            }
            
        except Exception as e:
            logger.error(f"Error uploading Excel: {e}", exc_info=True)
            return None
    
    def delete_excel(self, excel_id: str) -> bool:
        """
        Delete Excel: Remove from Cloudinary + soft delete in MongoDB.
        
        Args:
            excel_id: Excel record ID
        
        Returns:
            True if deleted, False otherwise
        """
        try:
            # Get Excel metadata
            excel = self.excel_repo.find_by_id(excel_id)
            if not excel:
                logger.warning(f"Excel not found: {excel_id}")
                return False
            
            logger.info(f"Deleting Excel: {excel_id}")
            
            # Step 1: Delete from Cloudinary
            cloudinary_deleted = self.cloudinary.delete_file(
                excel.cloudinary_id,
                resource_type='raw'
            )
            
            if not cloudinary_deleted:
                logger.warning(f"Failed to delete from Cloudinary: {excel.cloudinary_id}")
            
            # Step 2: Soft delete in MongoDB
            mongo_deleted = self.excel_repo.soft_delete_by_id(excel_id)
            
            if mongo_deleted:
                logger.info(f"✓ Excel deleted: {excel_id}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error deleting Excel: {e}", exc_info=True)
            return False
    
    def update_document_extracted_data(
        self,
        document_id: str,
        structured_data: Dict[str, Any]
    ) -> bool:
        """
        Update extracted data for a document.
        
        Args:
            document_id: Document ID
            structured_data: Extracted data dictionary
        
        Returns:
            True if updated, False otherwise
        """
        return self.document_repo.update_structured_data(document_id, structured_data)
    
    def get_document(self, document_id: str) -> Optional[Dict[str, Any]]:
        """
        Get document metadata.
        
        Args:
            document_id: Document ID
        
        Returns:
            Document data dictionary or None
        """
        document = self.document_repo.find_by_id(document_id)
        return document.to_dict() if document else None
    
    def get_user_documents(self, user_id: str, skip: int = 0, limit: int = 100) -> List[Dict[str, Any]]:
        """
        Get all documents for a user.
        
        Args:
            user_id: User ID
            skip: Number to skip
            limit: Maximum to return
        
        Returns:
            List of document dictionaries
        """
        documents = self.document_repo.find_by_user_id(user_id, skip, limit)
        return [doc.to_dict() for doc in documents]
