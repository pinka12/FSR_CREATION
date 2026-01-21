"""
Common Excel helper functions.
"""
import json
import logging
from typing import Dict, Any


logger = logging.getLogger("insurance_claim_processor")


def load_json(path: str) -> Dict[str, Any]:
    """
    Load JSON file.
    
    Args:
        path: Path to JSON file
        
    Returns:
        Loaded JSON data as dictionary
        
    Raises:
        Exception: If file cannot be loaded
    """
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Failed to load {path}: {str(e)}")
        raise
