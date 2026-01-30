"""
Document processing service for async extraction orchestration.
"""

import os
import asyncio
import threading
from typing import List, Dict, Callable, Optional
import logging

from src.agents.agent_invoker import extract_all_documents
from src.docs.categories import DocumentCategoryManager

logger = logging.getLogger("insurance_claim_processor")


class DocumentProcessingService:
    """Handles document processing orchestration with async/threading."""
    
    def __init__(self):
        """Initialize document processing service."""
        self.category_manager = DocumentCategoryManager()
    
    def process_documents_async(
        self,
        documents_by_category: Dict[str, List[str]],
        claim_id: Optional[str],
        user_id: str,
        openai_api_key: str,
        on_progress: Callable[[str], None],
        on_complete: Callable[[List[Dict], List[Dict]], None],
        on_error: Callable[[Exception], None]
    ) -> None:
        """
        Process documents asynchronously in a background thread.
        
        Args:
            documents_by_category: Dict mapping categories to file paths
            claim_id: Optional claim identifier
            openai_api_key: OpenAI API key for extraction
            on_progress: Callback for progress updates (message)
            on_complete: Callback for completion (documents, results)
            on_error: Callback for errors (exception)
        """
        thread = threading.Thread(
            target=self._run_extraction,
            args=(documents_by_category, claim_id, user_id, openai_api_key, on_progress, on_complete, on_error)
        )
        thread.start()
    
    def _run_extraction(
        self,
        documents_by_category: Dict[str, List[str]],
        claim_id: Optional[str],
        user_id: str,
        openai_api_key: str,
        on_progress: Callable[[str], None],
        on_complete: Callable[[List[Dict], List[Dict]], None],
        on_error: Callable[[Exception], None]
    ) -> None:
        """
        Internal method to run extraction in background thread.
        
        Args:
            documents_by_category: Dict mapping categories to file paths
            claim_id: Optional claim identifier
            openai_api_key: OpenAI API key
            on_progress: Progress callback
            on_complete: Completion callback
            on_error: Error callback
        """
        try:
            # Prepare document list
            documents = self._prepare_document_list(
                documents_by_category,
                claim_id,
                user_id,
                on_progress
            )
            
            if not documents:
                on_error(ValueError("No documents to process"))
                return
            
            on_progress(f"\nStarting parallel extraction for {len(documents)} document(s)...")
            logger.info(f"Starting parallel extraction for {len(documents)} documents")
            
            # Run async extraction
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            results = loop.run_until_complete(
                extract_all_documents(documents, openai_api_key)
            )
            loop.close()
            
            # Callback with results
            on_complete(documents, results)
        
        except Exception as e:
            logger.error(f"Fatal error in parallel extraction: {str(e)}", exc_info=True)
            on_error(e)
    
    def _prepare_document_list(
        self,
        documents_by_category: Dict[str, List[str]],
        claim_id: Optional[str],
        user_id: str,
        on_progress: Callable[[str], None]
    ) -> List[Dict]:
        """
        Prepare document list for agent extraction.
        
        Args:
            documents_by_category: Dict mapping categories to file paths
            claim_id: Optional claim identifier
            on_progress: Progress callback
            
        Returns:
            List of document dictionaries
        """
        documents = []
        doc_id_counter = 1
        
        for category, file_paths in documents_by_category.items():
            if not file_paths:
                continue
            
            display_name = self.category_manager.get_category_display_name(category)
            on_progress(f"\n[{display_name}] Preparing {len(file_paths)} document(s) for extraction...")
            
            # Group all files for this category into a single document entry
            filenames = [os.path.basename(fp) for fp in file_paths]
            documents.append({
                'file_path': file_paths if len(file_paths) > 1 else file_paths[0],  # List if multiple, single if one
                'category': category,
                'document_id': f"doc_{doc_id_counter}_{category}",
                'filename': filenames if len(filenames) > 1 else filenames[0],  # List if multiple, single if one
                'claim_id': claim_id,
                'user_id': user_id,
                'file_count': len(file_paths)
            })
            doc_id_counter += 1
        
        return documents
