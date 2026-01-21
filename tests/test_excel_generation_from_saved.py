"""
Test Excel generation using saved extracted data.
This avoids running AI extraction repeatedly during development.
"""

import json
import logging
from pathlib import Path
from src.excel.excel_populator import ExcelPopulator
from datetime import datetime

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)


def load_and_merge_extracted_data(extracted_dir: str = "extracted_texts/claims") -> dict:
    """
    Load all extracted JSON files and merge them.
    
    Args:
        extracted_dir: Directory containing extracted JSON files
        
    Returns:
        Merged data dictionary
    """
    extracted_path = Path(extracted_dir)
    json_files = list(extracted_path.glob("*.json"))
    
    if not json_files:
        raise ValueError(f"No JSON files found in {extracted_dir}")
    
    logger.info(f"Found {len(json_files)} extracted data files")
    
    merged_data = {}
    
    for json_file in json_files:
        logger.info(f"Loading: {json_file.name}")
        with open(json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Skip metadata section if present
        if "metadata" in data:
            data = {k: v for k, v in data.items() if k != "metadata"}
        
        # Merge each top-level key intelligently
        for key, value in data.items():
            if key not in merged_data:
                # First occurrence - just add it
                merged_data[key] = value
            elif isinstance(value, dict) and isinstance(merged_data[key], dict):
                # Both are dicts - merge nested values
                merged_data[key].update(value)
            elif isinstance(value, list):
                # Lists - append items (for invoice arrays, etc.)
                if not isinstance(merged_data[key], list):
                    merged_data[key] = [merged_data[key]]
                merged_data[key].extend(value)
            else:
                # Scalar value - override with latest
                merged_data[key] = value
    
    logger.info(f"Merged data has {len(merged_data)} top-level keys: {list(merged_data.keys())}")
    
    return merged_data


def test_excel_generation():
    """Test Excel generation with saved extracted data."""
    
    try:
        # 1. Load and merge extracted data
        logger.info("=" * 60)
        logger.info("Step 1: Loading extracted data files")
        logger.info("=" * 60)
        merged_data = load_and_merge_extracted_data()
        
        # 2. Initialize populator
        logger.info("\n" + "=" * 60)
        logger.info("Step 2: Initializing Excel Populator")
        logger.info("=" * 60)
        
        populator = ExcelPopulator(
            template_path="src/excel/template.xlsx",
            canonical_mapping_path="src/excel/canonical_mapping.json",
            excel_mapping_path="src/excel/excel_mapping_particulars.json",
            sheet_name="Particulars"
        )
        
        # 3. Populate Excel
        logger.info("\n" + "=" * 60)
        logger.info("Step 3: Populating Excel template")
        logger.info("=" * 60)
        
        output_path = f"output/test_excel_from_saved_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        success, stats = populator.populate(merged_data, output_path)
        
        # 4. Show results
        logger.info("\n" + "=" * 60)
        logger.info("RESULTS")
        logger.info("=" * 60)
        
        if success:
            logger.info(f"✓ SUCCESS! Excel generated: {output_path}")
            logger.info(f"\nPopulation Statistics:")
            logger.info(f"  Total fields in mapping: {stats['total_fields']}")
            logger.info(f"  Fields populated: {stats['populated']}")
            logger.info(f"  Fields skipped (missing data): {stats['skipped_missing']}")
            logger.info(f"  Errors: {stats['errors']}")
            
            if stats['populated'] == 0:
                logger.warning("\n⚠ WARNING: No fields were populated!")
                logger.warning("This suggests a data structure mismatch.")
                logger.info("\nTop-level keys in merged data:")
                for key in merged_data.keys():
                    if isinstance(merged_data[key], dict):
                        logger.info(f"  {key}: (dict with {len(merged_data[key])} fields)")
                    elif isinstance(merged_data[key], list):
                        logger.info(f"  {key}: (list with {len(merged_data[key])} items)")
                    else:
                        logger.info(f"  {key}: {type(merged_data[key]).__name__}")
        else:
            logger.error("✗ FAILED to generate Excel")
        
        return success
        
    except Exception as e:
        logger.error(f"Test failed: {str(e)}", exc_info=True)
        return False


if __name__ == "__main__":
    test_excel_generation()
