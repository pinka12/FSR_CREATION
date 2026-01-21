"""
Agent Invoker for parallel document extraction.
Maps document categories to extraction agents and runs all extractions in parallel.
"""

import asyncio
from typing import List, Dict, Any, Optional
from src.agents.document_agent import DocumentAgent
from src.agents.openai_extraction_agent import OpenAIExtractionAgent
from src.agents.prompts import DOCUMENT_PROMPTS
from src.db.repositories.document_repository import DocumentRepository

# Map category to prompt text (from prompt definitions)
CATEGORY_PROMPT_MAP = {
    'CLAIM_FORM': DOCUMENT_PROMPTS['CLAIM_FORM'],
    'DRIVING_LICENSE': DOCUMENT_PROMPTS['DRIVING_LICENSE'],
    'ESTIMATE_BILL': DOCUMENT_PROMPTS['ESTIMATE_BILL'],
    'RC': DOCUMENT_PROMPTS['RC'],
    'POLICY': DOCUMENT_PROMPTS['POLICY'],
    'FINAL_INVOICE': DOCUMENT_PROMPTS['FINAL_INVOICE']
}

async def extract_document_async(document: Dict[str, Any], openai_api_key: str, final_invoice_parts: List[str] = None) -> Dict[str, Any]:
    """
    Extract structured data for a single document using the correct agent and schema.
    Args:
        document: Dict with keys: file_path, category, document_id
        openai_api_key: API key for OpenAI
        final_invoice_parts: Optional list of part descriptions from final invoice (for ESTIMATE_BILL)
    Returns:
        Extraction result dict
    """
    import logging
    import os
    logger = logging.getLogger("insurance_claim_processor")
    
    category = document['category']
    file_path = document['file_path']
    doc_id = document['document_id']
    original_filename = document.get('filename')
    claim_id: Optional[str] = document.get('claim_id')
    user_id: Optional[str] = document.get('user_id')
    file_count = document.get('file_count', 1)
    
    # Handle both single file and multiple files
    file_paths = file_path if isinstance(file_path, list) else [file_path]
    filenames = original_filename if isinstance(original_filename, list) else [original_filename]
    
    logger.info(f"\n{'='*80}")
    logger.info(f"[Agent Invoker] Starting extraction for document: {doc_id}")
    logger.info(f"[Agent Invoker] Category: {category}")
    logger.info(f"[Agent Invoker] File Count: {file_count}")
    logger.info(f"[Agent Invoker] File Paths: {file_paths}")
    logger.info(f"[Agent Invoker] File Names: {filenames}")
    logger.info(f"{'='*80}\n")
    
    agent = DocumentAgent(
        document_id=doc_id,
        document_category=category,
        openai_agent=OpenAIExtractionAgent(api_key=openai_api_key)
    )
    
    # Retrieve the prompt for the category
    prompt = CATEGORY_PROMPT_MAP.get(category.upper())
    
    if not prompt:
        logger.error(f"\u26a0\ufe0f  No prompt found for category: {category}")
        return {
            "success": False,
            "error": f"No prompt mapping for category: {category}",
            "document_id": doc_id
        }
    
    # Log which prompt is being used
    prompt_preview = prompt[:200].replace('\n', ' ')
    logger.info(f"[PROMPT DEBUG] Using prompt for category '{category}': {prompt_preview}...")
    
    # For ESTIMATE_BILL, enhance prompt with final invoice parts list
    if category.upper() == 'ESTIMATE_BILL' and final_invoice_parts:
        logger.info(f"[Agent Invoker] Enhancing ESTIMATE_BILL prompt with {len(final_invoice_parts)} final invoice parts")
        parts_list_str = "\n- ".join(final_invoice_parts)
        prompt = prompt + f"\n\n**FINAL INVOICE PARTS LIST (for matching reference):**\n- {parts_list_str}\n\nPlease match each estimated part to the most appropriate part from the above list using the 'matched_final_bill_part_description' field."
    
    result = await agent.extract_with_retry(
        image_path=file_path,
        prompt=prompt,
        prompt_template=None,
        max_retries=2
    )
    
    # Log what schema fields were returned
    if result.get('success') and result.get('extracted_data'):
        extracted_keys = list(result['extracted_data'].keys())
        logger.info(f"[EXTRACTION DEBUG] Extracted data keys: {extracted_keys}")
        
        # Check for labour charges in the extracted data
        labour_charges = result['extracted_data'].get('labour_charges')
        if labour_charges is not None:
            logger.info(f"[LABOUR DEBUG] Labour charges found: {labour_charges}")
        else:
            logger.warning(f"[LABOUR DEBUG] Labour charges field is MISSING or NULL in extracted data for category: {category}")
        
        # Check all top-level fields for labour-related data
        for key, value in result['extracted_data'].items():
            if 'labour' in key.lower() or 'labor' in key.lower():
                logger.info(f"[LABOUR DEBUG] Found labour-related field '{key}': {value}")
        
        if 'parts_list' in result['extracted_data'] and result['extracted_data']['parts_list']:
            first_part = result['extracted_data']['parts_list'][0]
            part_fields = list(first_part.keys())
            logger.info(f"[EXTRACTION DEBUG] First part fields: {part_fields}")
            
            # Check if any part has labour-related fields
            for i, part in enumerate(result['extracted_data']['parts_list'][:3]):  # Check first 3 parts
                for key, value in part.items():
                    if 'labour' in key.lower() or 'labor' in key.lower():
                        logger.info(f"[LABOUR DEBUG] Part {i+1} has labour field '{key}': {value}")
            
            if 'assessed_amount' in part_fields and 'part_material' in part_fields:
                detected_schema = "FINAL_INVOICE"
            elif 'price' in part_fields and 'matched_final_bill_part_description' in part_fields:
                detected_schema = "ESTIMATE_BILL"
            else:
                detected_schema = "UNKNOWN"
            logger.info(f"[EXTRACTION DEBUG] Detected schema: {detected_schema} for category: {category}")      
            if detected_schema != category:
                logger.warning(f"[EXTRACTION WARNING] Mismatch between expected category '{category}' and detected schema '{detected_schema}'")
    
    logger.info(f"\n{'='*80}")
    logger.info(f"[Agent Invoker] Completed extraction for document: {doc_id}")
    logger.info(f"[Agent Invoker] Success: {result.get('success', False)}")
    logger.info(f"[Agent Invoker] Processing Time: {result.get('processing_time', 0):.2f}s")
    logger.info(f"{'='*80}\n")

    return result

async def extract_all_documents(documents: List[Dict[str, Any]], openai_api_key: str) -> List[Dict[str, Any]]:
    """
    Run document extractions with dependency:
    - FINAL_INVOICE runs first
    - ESTIMATE_BILL runs after FINAL_INVOICE (with context from final invoice parts)
    - All other documents run in parallel
    
    Returns results in the SAME ORDER as input documents list.
    """
    import logging
    logger = logging.getLogger("insurance_claim_processor")
    
    # Separate documents by category
    final_invoice_docs = [d for d in documents if d['category'] == 'FINAL_INVOICE']
    estimate_docs = [d for d in documents if d['category'] == 'ESTIMATE_BILL']
    other_docs = [
        d for d in documents
        if d['category'] not in ('FINAL_INVOICE', 'ESTIMATE_BILL')
    ]

    # Use dict to map document_id -> result to maintain order
    results_dict: Dict[str, Dict[str, Any]] = {}
    final_invoice_parts = []

    # 1️⃣ Run FINAL_INVOICE first (serial, must complete)
    if final_invoice_docs:
        final_invoice_tasks = [
            extract_document_async(doc, openai_api_key)
            for doc in final_invoice_docs
        ]
        final_invoice_results = await asyncio.gather(*final_invoice_tasks)
        
        # Store in dict by document_id
        for doc, result in zip(final_invoice_docs, final_invoice_results):
            results_dict[doc['document_id']] = result
        
        # Extract parts list from final invoice for estimate matching
        for result in final_invoice_results:
            if result.get('success') and result.get('extracted_data'):
                parts = result['extracted_data'].get('parts_list', [])
                if parts:
                    final_invoice_parts.extend([p.get('description') for p in parts if p.get('description')])
        
        if final_invoice_parts:
            logger.info(f"✓ Extracted {len(final_invoice_parts)} parts from FINAL_INVOICE for estimate matching")
            logger.debug(f"Final invoice parts: {final_invoice_parts[:5]}...")  # Log first 5

    # 2️⃣ Run all OTHER documents in parallel
    if other_docs:
        other_tasks = [
            extract_document_async(doc, openai_api_key)
            for doc in other_docs
        ]
        other_results = await asyncio.gather(*other_tasks)
        
        # Store in dict by document_id
        for doc, result in zip(other_docs, other_results):
            results_dict[doc['document_id']] = result

    # 3️⃣ Run ESTIMATE_BILL last (after FINAL_INVOICE, with context)
    if estimate_docs:
        estimate_tasks = [
            extract_document_async(doc, openai_api_key, final_invoice_parts)
            for doc in estimate_docs
        ]
        estimate_results = await asyncio.gather(*estimate_tasks)
        
        # Store in dict by document_id
        for doc, result in zip(estimate_docs, estimate_results):
            results_dict[doc['document_id']] = result

    # Return results in the SAME ORDER as input documents
    return [results_dict[doc['document_id']] for doc in documents]
