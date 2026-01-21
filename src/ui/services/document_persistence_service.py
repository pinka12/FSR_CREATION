"""
Document persistence service for saving extracted data to database.
"""

from typing import Dict, Optional
import logging

from src.docs.extractor import DocumentExtractor
from src.db.repositories.document_repository import DocumentRepository
from src.db.models.document import Document as DocumentModel
from src.db.services.cloudinary_service import CloudinaryService

logger = logging.getLogger("insurance_claim_processor")


class DocumentPersistenceService:
    """Handles saving extracted document data to the database."""
    
    def __init__(self):
        """Initialize document persistence service."""
        self.extractor = DocumentExtractor()
        self.cloudinary = CloudinaryService()
    
    def save_document(
        self,
        doc_info: Dict,
        extraction_result: Dict,
        user_id: str,
        document_repo: DocumentRepository
    ) -> Optional[DocumentModel]:
        """
        Save a document with extracted data to the database.
        Handles both single-file and multi-file scenarios.
        
        Args:
            doc_info: Document information (file_path, category, filename, claim_id)
                     - filename can be a string (single file) or list (multi-file)
                     - file_path can be a string (single file) or list (multi-file)
            extraction_result: Result from agent extraction
            user_id: User identifier
            document_repo: Document repository instance
            
        Returns:
            Saved document model (last one if multi-file) or None if failed
            
        Raises:
            Exception: If save operation fails
        """
        filename = doc_info['filename']
        category = doc_info['category']
        file_path = doc_info['file_path']
        claim_id = doc_info.get('claim_id')
        file_count = doc_info.get('file_count', 1)
        
        # Check if extraction was successful
        if not extraction_result.get('success'):
            error_msg = extraction_result.get('error', 'Unknown error')
            logger.error(f"Extraction failed for {filename}: {error_msg}")
            raise ValueError(f"Extraction failed: {error_msg}")
        
        extracted_data = extraction_result.get('extracted_data', {})
        
        # Log what we're about to wrap
        logger.info(f"[WRAP DEBUG] Category: {category}")
        logger.info(f"[WRAP DEBUG] Extracted data keys: {list(extracted_data.keys()) if extracted_data else 'None'}")
        if extracted_data and 'parts_list' in extracted_data and extracted_data['parts_list']:
            first_part = extracted_data['parts_list'][0]
            logger.info(f"[WRAP DEBUG] First part fields: {list(first_part.keys())}")
            logger.info(f"[WRAP DEBUG] First part sample: {first_part}")
        
        # Wrap extracted data in proper nested structure based on category
        wrapped_data = self._wrap_extracted_data(extracted_data, category)

        # Handle multi-file scenario: Multiple files processed together as one extraction
        if isinstance(filename, list) and isinstance(file_path, list):
            logger.info(f"Saving {len(filename)} files with combined extraction data")
            saved_documents = []
            
            for idx, (single_filename, single_file_path) in enumerate(zip(filename, file_path)):
                logger.info(f"  [{idx+1}/{len(filename)}] Uploading {single_filename}")
                
                # Upload each file to Cloudinary
                upload_info = self.cloudinary.upload_document(
                    file_path=single_file_path,
                    original_filename=single_filename
                )

                if not upload_info:
                    raise ValueError(f"Failed to upload document to Cloudinary: {single_filename}")

                # Detect file type
                file_type = self.extractor.get_file_type(single_file_path) or upload_info.get("format", "").lower()

                # Create document record with the SAME extracted data
                saved_document = document_repo.create_document(
                    user_id=user_id,
                    original_filename=single_filename,
                    file_type=file_type,
                    cloudinary_id=upload_info.get("cloudinary_id", ""),
                    blob_url=upload_info.get("blob_url", ""),
                    file_size=int(upload_info.get("file_size", 0)),
                    document_category=category,
                    claim_id=claim_id,
                    thumbnail_url=upload_info.get("thumbnail_url"),
                    structured_data=wrapped_data  # Use wrapped data
                )

                if not saved_document:
                    raise ValueError(f"Failed to persist document metadata: {single_filename}")

                logger.info(f"  ✓ Successfully saved: {single_filename} (ID: {saved_document.id})")
                saved_documents.append(saved_document)
            
            # Return the last saved document (or could return list if needed)
            return saved_documents[-1] if saved_documents else None
        
        # Single file scenario (original logic)
        else:
            # Upload to Cloudinary to get required storage metadata
            upload_info = self.cloudinary.upload_document(
                file_path=file_path,
                original_filename=filename
            )

            if not upload_info:
                raise ValueError("Failed to upload document to Cloudinary")

            # Detect file type (fallback to extractor; else use Cloudinary format)
            file_type = self.extractor.get_file_type(file_path) or upload_info.get("format", "").lower()

            # Create document via repository with all required fields
            saved_document = document_repo.create_document(
                user_id=user_id,
                original_filename=filename,
                file_type=file_type,
                cloudinary_id=upload_info.get("cloudinary_id", ""),
                blob_url=upload_info.get("blob_url", ""),
                file_size=int(upload_info.get("file_size", 0)),
                document_category=category,
                claim_id=claim_id,
                thumbnail_url=upload_info.get("thumbnail_url"),
                structured_data=wrapped_data  # Use wrapped data
            )

            if not saved_document:
                raise ValueError(f"Failed to persist document metadata: {filename}")

            logger.info(f"✓ Successfully saved document: {filename} (ID: {saved_document.id})")
            return saved_document
    
    def _wrap_extracted_data(self, extracted_data: Dict, category: str) -> Dict:
        """
        Wrap extracted data in proper nested structure based on document category.
        
        Args:
            extracted_data: Flat extracted data from AI
            category: Document category
            
        Returns:
            Properly nested dictionary
        """
        # Map category to wrapper key
        category_mapping = {
            "RC": "rc_details",
            "CLAIM_FORM": "claim_summary",
            "DRIVING_LICENSE": "driver_licence_details",
            "DL": "driver_licence_details",
            "POLICY": "policy_details",
            "ESTIMATE_BILL": "invoice_details",           # Estimate bill contains estimated rates
            "FINAL_INVOICE": "final_invoice_details",    # Final invoice with assessed amounts
            "INVOICE": "final_invoice_details",
            "BILL": "invoice_details"
}
        
        wrapper_key = category_mapping.get(category.upper())
        
        if wrapper_key:
            logger.info(f"Wrapping extracted data in '{wrapper_key}' for category: {category}")
            return {wrapper_key: extracted_data}
        else:
            # Unknown category - return as-is
            logger.warning(f"Unknown category '{category}', storing data as-is")
            return extracted_data
    
    def save_documents_batch(
        self,
        documents: list,
        results: list,
        user_id: str,
        document_repo: DocumentRepository
    ) -> tuple[int, int, list]:
        """
        Save multiple documents in batch.
        
        Args:
            documents: List of document info dictionaries
            results: List of extraction results
            user_id: User identifier
            document_repo: Document repository instance
            
        Returns:
            Tuple of (success_count, error_count, error_messages)
        """
        success_count = 0
        error_count = 0
        error_messages = []
        
        for doc, result in zip(documents, results):
            filename = doc['filename']
            file_count = doc.get('file_count', 1)
            
            # Handle display name for logging
            if isinstance(filename, list):
                display_name = f"{len(filename)} files ({', '.join(filename)})"
            else:
                display_name = filename
            
            try:
                self.save_document(doc, result, user_id, document_repo)
                # If multi-file, count all files in the batch
                success_count += file_count
            
            except Exception as e:
                error_msg = f"{display_name}: {str(e)}"
                error_messages.append(error_msg)
                error_count += file_count
                logger.error(f"Error saving {display_name}: {str(e)}", exc_info=True)
        
        return success_count, error_count, error_messages
