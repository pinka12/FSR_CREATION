"""
Aggregation service to combine per-document extracted data into a single claim-level JSON
and optionally cache it to the filesystem during development.
"""

import os
import json
from datetime import datetime
from typing import Dict, List, Any, Optional
import logging

logger = logging.getLogger("insurance_claim_processor")

# Map document categories to aggregated JSON keys
CATEGORY_TO_SECTION = {
    'CLAIM_FORM': 'claim_summary',
    'DRIVING_LICENSE': 'driver_licence_details',
    'RC': 'rc_details',
    'POLICY': 'policy_details',
    'ESTIMATE_BILL': 'invoice_details',          # Estimate bill with estimated rates
    'FINAL_INVOICE': 'final_invoice_details'     # Final invoice with assessed amounts
}

class AggregationService:
    """Build and cache aggregated JSON across multiple extracted documents."""

    def aggregate_results(self, documents: List[Dict[str, Any]], results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Combine extracted results by category into a single JSON structure.

        Args:
            documents: List of original document infos (file_path, category, filename, claim_id, user_id)
            results: List of extraction result dicts from agents

        Returns:
            Aggregated JSON dictionary
        """
        aggregated: Dict[str, Any] = {}

        # Build metadata for traceability
        claim_id = (documents[0].get('claim_id') if documents else None)
        meta = {
            'claim_id': claim_id,
            'generated_at': datetime.utcnow().isoformat() + 'Z',
            'document_count': len(documents),
            'sources': [
                {
                    'document_id': d.get('document_id'),
                    'filename': d.get('filename'),
                    'category': d.get('category'),
                    'file_path': d.get('file_path')
                } for d in documents
            ]
        }

        for doc, res in zip(documents, results):
            category = str(doc.get('category', '')).upper()
            section = CATEGORY_TO_SECTION.get(category)
            if not section:
                logger.warning(f"Unknown category for aggregation: {category}")
                continue
            data = res.get('extracted_data') if res else None
            if not data:
                logger.info(f"No extracted data for {doc.get('filename')} ({category})")
                continue
            aggregated[section] = data

        aggregated['metadata'] = meta
        return aggregated

    def get_cache_path(self, claim_id: Optional[str], user_id: Optional[str] = None) -> str:
        if claim_id:
            filename = f"claim_{claim_id}.json"
        elif user_id:
            timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
            filename = f"user_{user_id[:8]}_{timestamp}.json"
        else:
            timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
            filename = f"extraction_{timestamp}.json"
        return os.path.join(self.base_dir, filename)

    def save_cache(self, claim_id: Optional[str], data: Dict[str, Any], user_id: Optional[str] = None) -> str:
        """Persist aggregated JSON to the filesystem for development caching."""
        path = self.get_cache_path(claim_id, user_id)
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return path

    def load_cache(self, claim_id: Optional[str], user_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Load aggregated JSON cache if it exists."""
        path = self.get_cache_path(claim_id, user_id)
        if os.path.exists(path):
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Failed to load aggregated cache {path}: {e}")
        return None
