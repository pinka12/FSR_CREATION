"""
Document Agent for category-specific extraction.
Each document gets its own specialized agent instance.
"""


import json
import logging
from typing import Dict, Any
from datetime import datetime
from .openai_extraction_agent import OpenAIExtractionAgent

logger = logging.getLogger("insurance_claim_processor")


class DocumentAgent:
    """
    Agent responsible for extracting structured data from a specific document using OpenAI.
    Each document category can have its own handler for pre/post-processing and validation.
    """

    def __init__(self, document_id: str, document_category: str, openai_agent: OpenAIExtractionAgent):
        """
        Initialize Document Agent.
        Args:
            document_id: Unique identifier for the document
            document_category: Category of the document (e.g., 'CLAIM_FORM', 'RC')
            openai_agent: OpenAIExtractionAgent instance
        """
        self.document_id = document_id
        self.category = document_category.upper()
        self.openai_agent = openai_agent
        logger.info(f"[Document Agent] Initialized for {self.document_id} ({self.category})")

    async def extract(self, image_path: str, prompt: str, prompt_template: str = None) -> Dict[str, Any]:
        """
        Extract structured data from an image using OpenAI and a prompt.
        Args:
            image_path: Path to the image file
            prompt: Fully-formed extraction prompt text
            prompt_template: Optional prompt template string (unused for now)
        Returns:
            Dictionary with extraction results
        """
        logger.info(f"[Document Agent] Starting extraction for {self.document_id}")
        start_time = datetime.now()
        result = {
            'document_id': self.document_id,
            'category': self.category,
            'success': False,
            'extracted_data': {},
            'error': None,
            'validation_error': None,
            'processing_time': 0
        }
        try:
            # Step 1: Preprocess (if needed)
            logger.debug(f"[Document Agent] Preprocessing image for {self.document_id}")
            # (Optional) Add image preprocessing here if needed

            # Step 2: Call OpenAI extraction agent
            logger.debug(f"[Document Agent] Calling OpenAI for {self.document_id}")
            # Pass the prompt to the OpenAI agent
            openai_response = await self.openai_agent.extract(image_path, prompt)

            # Step 3: Handle response directly (no handler)
            if not openai_response.get('success'):
                error = openai_response.get('error', 'Extraction failed')
                logger.error(f"[Document Agent] OpenAI extraction failed: {error}")
                result['error'] = error
                result['processing_time'] = (datetime.now() - start_time).total_seconds()
                return result

            extracted_data = openai_response.get('data') or {}

            processing_time = (datetime.now() - start_time).total_seconds()
            result.update({
                'success': True,
                'extracted_data': extracted_data,
                'processing_time': processing_time,
                'is_validated': True
            })
            logger.info(f"[Document Agent] Successfully extracted data from {self.document_id} in {processing_time:.2f}s")
        except Exception as e:
            error_msg = f"Error during extraction: {str(e)}"
            logger.error(f"[Document Agent] ===== EXTRACTION ERROR FOR {self.document_id} =====")
            logger.error(f"[Document Agent] Image Path: {image_path}")
            logger.error(f"[Document Agent] Category: {self.category}")
            logger.error(f"[Document Agent] Error: {error_msg}")
            logger.error(f"[Document Agent] ===============================================", exc_info=True)
            result['error'] = error_msg
            result['processing_time'] = (datetime.now() - start_time).total_seconds()
        return result
    
    async def extract_with_retry(self, image_path: str, prompt: str, prompt_template: str = None, max_retries: int = 2) -> Dict[str, Any]:
        """
        Extract with automatic retry on failure.
        Args:
            image_path: Path to the image file
            prompt: Fully-formed extraction prompt text
            prompt_template: Optional prompt template string
            max_retries: Maximum number of retry attempts
        Returns:
            Dictionary with extraction results
        """
        for attempt in range(max_retries + 1):
            if attempt > 0:
                logger.info(f"[Document Agent] Retry attempt {attempt}/{max_retries} for {self.document_id}")
            result = await self.extract(image_path, prompt, prompt_template)
            if result['success'] and not result.get('validation_error'):
                return result
            if attempt < max_retries:
                logger.warning(f"[Document Agent] Extraction failed for {self.document_id}, retrying...")
        logger.error(f"[Document Agent] All retry attempts exhausted for {self.document_id}")
        return result
    
    def get_category_info(self) -> Dict[str, Any]:
        """
        Get information about this agent's category.
        
        Returns:
            Dictionary with category information
        """
        return {
            'document_id': self.document_id,
            'category': self.category
        }
