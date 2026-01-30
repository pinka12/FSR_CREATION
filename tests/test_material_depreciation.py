"""
Test material-based depreciation for assessment sheet.
"""
from datetime import datetime
import json
import logging
from pathlib import Path
from src.excel.excel_populator import ExcelPopulator

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)


def create_test_data_with_materials():
    """Create test data with part_material and quantity fields."""
    return {
        "rc_details": {
            "vehicle_age": 3  # 3 years old vehicle (metal parts will get 15% depreciation)
        },
        "claim_summary": {
            "invoice_number": "INV-2026-001",
            "vehicle_registration_number": "MH12AB1234",
            "parts_list": [
                {
                    "description": "Front Bumper",
                    "assessed_amount": 5000,
                    "quantity": 1,
                    "part_material": "rubber"  # Should get 50% depreciation
                },
                {
                    "description": "Door Panel",
                    "assessed_amount": 8000,
                    "quantity": 2,
                    "part_material": "metal"  # Should get 15% (age=3 years)
                },
                {
                    "description": "Windshield",
                    "assessed_amount": 12000,
                    "quantity": 1,
                    "part_material": "glass"  # Should get 30% depreciation
                },
                {
                    "description": "Paint Job",
                    "assessed_amount": 15000,
                    "quantity": 1,
                    "part_material": "paint"  # Should get 12% depreciation
                },
                {
                    "description": "Mirror Assembly",
                    "assessed_amount": 3000,
                    "quantity": 2,
                    "part_material": "other"  # Should get 0% depreciation
                }
            ],
            "labour_charges_list": [
                {
                    "description": "Dismantling",
                    "assessed_amount": 2000
                },
                {
                    "description": "Painting",
                    "assessed_amount": 3000
                }
            ]
        },
        "policy_details": {
            "less_excess": 1000
        }
    }


def test_material_depreciation():
    """Test assessment population with material-based depreciation."""
    
    logger.info("=" * 70)
    logger.info("Testing Material-Based Depreciation")
    logger.info("=" * 70)
    
    try:
        # Create test data
        test_data = create_test_data_with_materials()
        
        # Save test data
        test_data_path = "extracted_texts/claims/test_materials.json"
        Path(test_data_path).parent.mkdir(parents=True, exist_ok=True)
        with open(test_data_path, 'w', encoding='utf-8') as f:
            json.dump(test_data, f, indent=2)
        logger.info(f"✓ Test data saved: {test_data_path}")
        
        # Initialize populator
        logger.info("\n" + "=" * 70)
        logger.info("Initializing Excel Populator")
        logger.info("=" * 70)
        
        populator = ExcelPopulator(
            template_path="src/excel/template.xlsx",
            canonical_mapping_path="src/excel/canonical_mapping.json",
            excel_mapping_path="src/excel/excel_mapping_particulars.json",
            sheet_name="Particulars",
            canonical_mapping_assessment_path="src/excel/canonical_mapping_assessment.json",
            excel_mapping_assessment_path="src/excel/excel_mapping_assessment.json"
        )
        
        # Populate assessment sheet
        logger.info("\n" + "=" * 70)
        logger.info("Populating Assessment Sheet")
        logger.info("=" * 70)
        
        output_path = f"output/test_material_depreciation_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        success, stats = populator.populate_assessment_sheet(test_data, output_path)
        
        # Show results
        logger.info("\n" + "=" * 70)
        logger.info("RESULTS")
        logger.info("=" * 70)
        
        if success:
            logger.info(f"✓ SUCCESS! Excel generated: {output_path}")
            logger.info(f"\nExpected Depreciation Rates:")
            logger.info(f"  Rubber (Front Bumper):     50%")
            logger.info(f"  Metal (Door Panel):        15% (age=3 years)")
            logger.info(f"  Glass (Windshield):        30%")
            logger.info(f"  Paint (Paint Job):         12%")
            logger.info(f"  Other (Mirror Assembly):    0%")
            logger.info(f"\nPopulation Statistics:")
            logger.info(f"  Tables populated: {stats['tables_populated']}")
            logger.info(f"  Total rows added: {stats['rows_added']}")
            logger.info(f"  Errors: {stats['errors']}")
            logger.info(f"\n✓ Please open the Excel file to verify:")
            logger.info(f"  1. Quantity column (L) is populated")
            logger.info(f"  2. Part Material column (N) is populated")
            logger.info(f"  3. Depreciation rates (G) are auto-calculated based on material")
            logger.info(f"  4. All formulas work correctly")
        else:
            logger.error("✗ FAILED to generate Excel")
        
        return success
        
    except Exception as e:
        logger.error(f"Test failed: {str(e)}", exc_info=True)
        return False


if __name__ == "__main__":
    test_material_depreciation()
