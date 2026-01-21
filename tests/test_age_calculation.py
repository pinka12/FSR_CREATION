"""
Test vehicle age calculation from registration date.
"""
import json
import logging
from pathlib import Path
from src.excel.excel_populator import ExcelPopulator
from datetime import datetime, timedelta

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)


def create_test_data_with_registration_date():
    """Create test data with registration date for age calculation."""
    
    # Create a registration date 36 months ago (3 years)
    reg_date = datetime.now() - timedelta(days=36*30)  # Approximately 36 months
    reg_date_str = reg_date.strftime("%Y-%m-%d")
    
    return {
        "rc_details": {
            "date_of_registration": reg_date_str  # Will be calculated to ~36 months
        },
        "claim_summary": {
            "invoice_number": "INV-2026-002",
            "vehicle_registration_number": "MH12CD5678",
            "parts_list": [
                {
                    "description": "Front Door Panel",
                    "assessed_amount": 10000,
                    "quantity": 1,
                    "part_material": "metal"  # Should get 15% (36 months)
                },
                {
                    "description": "Bumper",
                    "assessed_amount": 5000,
                    "quantity": 1,
                    "part_material": "rubber"  # Should get 50%
                }
            ],
            "labour_charges_list": [
                {
                    "description": "Panel Replacement",
                    "assessed_amount": 2000
                }
            ]
        },
        "policy_details": {
            "less_excess": 1000
        }
    }


def test_age_calculation():
    """Test vehicle age calculation from registration date."""
    
    logger.info("=" * 70)
    logger.info("Testing Vehicle Age Calculation from Registration Date")
    logger.info("=" * 70)
    
    try:
        # Create test data
        test_data = create_test_data_with_registration_date()
        
        reg_date = test_data["rc_details"]["date_of_registration"]
        logger.info(f"Registration Date: {reg_date}")
        
        # Calculate expected age
        from src.excel.assessment.date_utils import calculate_vehicle_age_in_months
        expected_age = calculate_vehicle_age_in_months(reg_date)
        logger.info(f"Expected Vehicle Age: {expected_age} months")
        
        # Save test data
        test_data_path = "extracted_texts/claims/test_age_calculation.json"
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
        
        output_path = "output/test_age_calculation.xlsx"
        success, stats = populator.populate_assessment_sheet(test_data, output_path)
        
        # Show results
        logger.info("\n" + "=" * 70)
        logger.info("RESULTS")
        logger.info("=" * 70)
        
        if success:
            logger.info(f"✓ SUCCESS! Excel generated: {output_path}")
            logger.info(f"\nVehicle Age Calculation:")
            logger.info(f"  Registration Date: {reg_date}")
            logger.info(f"  Calculated Age: {expected_age} months (~{expected_age/12:.1f} years)")
            logger.info(f"\nExpected Depreciation Rates:")
            
            # Determine expected metal depreciation based on age
            if expected_age < 6:
                metal_dep = 0
            elif expected_age < 12:
                metal_dep = 5
            elif expected_age < 24:
                metal_dep = 10
            elif expected_age < 36:
                metal_dep = 15
            elif expected_age < 48:
                metal_dep = 25
            elif expected_age < 60:
                metal_dep = 35
            elif expected_age < 120:
                metal_dep = 40
            else:
                metal_dep = 50
            
            logger.info(f"  Metal (Front Door Panel): {metal_dep}% (age={expected_age} months)")
            logger.info(f"  Rubber (Bumper):          50%")
            
            logger.info(f"\nPopulation Statistics:")
            logger.info(f"  Tables populated: {stats['tables_populated']}")
            logger.info(f"  Total rows added: {stats['rows_added']}")
            logger.info(f"  Errors: {stats['errors']}")
        else:
            logger.error("✗ FAILED to generate Excel")
        
        return success
        
    except Exception as e:
        logger.error(f"Test failed: {str(e)}", exc_info=True)
        return False


if __name__ == "__main__":
    test_age_calculation()
