"""
Test script for Assessment Sheet Excel population
Tests dynamic table population with invoice data.
"""

import os
import json
import logging
from datetime import datetime
from src.excel.excel_populator import ExcelPopulator

# Setup logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def test_assessment_population():
    """Test populating assessment sheet with invoice data."""
    
    # Paths
    template_path = "src/excel/template.xlsx"  # UPDATE THIS
    canonical_mapping_path = "src/excel/canonical_mapping.json"
    canonical_mapping_assessment_path = "src/excel/canonical_mapping_assessment.json"
    excel_mapping_path = "src/excel/excel_mapping_assessment.json"
    
    extracted_data_path = "extracted_texts/claims/test.json"  # UPDATE THIS
    output_path = f"output/test_assessment_output_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    
    # Check if files exist
    if not os.path.exists(extracted_data_path):
        logger.error(f"Extracted data file not found: {extracted_data_path}")
        return
    
    # Load extracted data
    with open(extracted_data_path, 'r', encoding='utf-8') as f:
        extracted_data = json.load(f)
    
    logger.info("=" * 80)
    logger.info("ASSESSMENT SHEET POPULATION TEST")
    logger.info("=" * 80)
    
    # Print data structure
    logger.info(f"Vehicle: {extracted_data.get('claim_summary', {}).get('vehicle_registration_number')}")
    logger.info(f"Invoice: {extracted_data.get('claim_summary', {}).get('invoice_number')}")
    logger.info(f"Parts count: {len(extracted_data.get('claim_summary', {}).get('parts_list', []))}")
    logger.info(f"Labour count: {len(extracted_data.get('claim_summary', {}).get('labour_charges_list', []))}")
    
    # Initialize populator with assessment mapping
    populator = ExcelPopulator(
        template_path=template_path,
        canonical_mapping_path=canonical_mapping_path,
        excel_mapping_path="src/excel/excel_mapping_particulars.json",  # For Particulars sheet
        canonical_mapping_assessment_path=canonical_mapping_assessment_path,
        excel_mapping_assessment_path=excel_mapping_path  # For Assessment sheet
    )
    
    # Populate assessment sheet
    logger.info("\nPopulating assessment sheet...")
    success, stats = populator.populate_assessment_sheet(extracted_data, output_path)
    
    # Print results
    logger.info("\n" + "=" * 80)
    if success:
        logger.info("✓ ASSESSMENT POPULATION SUCCESSFUL")
        logger.info(f"Output saved to: {output_path}")
        logger.info("\nStatistics:")
        logger.info(f"  Fixed cells populated: {stats.get('populated', 0)}")
        logger.info(f"  Tables populated: {stats.get('tables_populated', 0)}")
        logger.info(f"  Total rows added: {stats.get('rows_added', 0)}")
        logger.info(f"  Errors: {stats.get('errors', 0)}")
    else:
        logger.error("✗ ASSESSMENT POPULATION FAILED")
        logger.error(f"Stats: {stats}")
    logger.info("=" * 80)
    
    return success, stats


def test_particulars_population():
    """Test populating particulars sheet (existing functionality)."""
    
    # This is for testing the existing Particulars sheet population
    # Add paths and call populate() method
    logger.info("\nParticulars population test - To be implemented")
    pass


if __name__ == "__main__":
    logger.info("Starting Excel Population Tests\n")
    
    # Test 1: Assessment Sheet
    logger.info("TEST 1: Assessment Sheet Population")
    logger.info("-" * 80)
    try:
        success, stats = test_assessment_population()
    except Exception as e:
        logger.error(f"Assessment test failed: {str(e)}", exc_info=True)
    
    logger.info("\n\nAll tests completed!")
