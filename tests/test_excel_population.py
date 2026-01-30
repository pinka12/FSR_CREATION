"""
Standalone test script for Excel population.
Tests the Excel populator without running the full application.
"""

import os
import sys
import logging
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.excel.excel_populator import ExcelPopulator, generate_output_filename
from src.utils.logger import setup_logger

# Setup logging
logger = setup_logger()


def test_excel_population():
    """Test Excel population with sample data."""
    
    print("=" * 80)
    print("EXCEL POPULATION TEST")
    print("=" * 80)
    
    # Define paths
    template_path = "src/excel/template.xlsx"
    canonical_mapping_path = "src/excel/canonical_mapping.json"
    excel_mapping_path = "src/excel/excel_mapping_particulars.json"
    
    # Sample data file
    sample_data_path = "extracted_texts/claims/user_695fc203_20260110_165437.json"
    
    # Output directory
    output_dir = "output"
    os.makedirs(output_dir, exist_ok=True)
    
    # Generate output filename
    output_filename = generate_output_filename(user_id="695fc203")
    output_path = os.path.join(output_dir, output_filename)
    
    # Verify files exist
    print("\n[1] Verifying input files...")
    files_to_check = [
        ("Template", template_path),
        ("Canonical Mapping", canonical_mapping_path),
        ("Excel Mapping", excel_mapping_path),
        ("Sample Data", sample_data_path)
    ]
    
    for name, path in files_to_check:
        if os.path.exists(path):
            print(f"  ✓ {name}: {path}")
        else:
            print(f"  ✗ {name}: {path} NOT FOUND")
            return False
    
    try:
        # Initialize populator
        print("\n[2] Initializing Excel Populator...")
        populator = ExcelPopulator(
            template_path=template_path,
            canonical_mapping_path=canonical_mapping_path,
            excel_mapping_path=excel_mapping_path,
            sheet_name="Particulars"
        )
        print("  ✓ Populator initialized")
        
        # Populate Excel
        print("\n[3] Populating Excel from sample data...")
        print(f"  Input: {sample_data_path}")
        print(f"  Output: {output_path}")
        
        success, stats = populator.populate_from_file(
            extracted_data_path=sample_data_path,
            output_path=output_path
        )
        
        # Display results
        print("\n" + "=" * 80)
        if success:
            print("✓ EXCEL POPULATION SUCCESSFUL")
            print("=" * 80)
            print(f"\nStatistics:")
            print(f"  Total Fields Mapped:    {stats['total_fields']}")
            print(f"  Cells Populated:        {stats['populated']}")
            print(f"  Skipped (Missing Data): {stats['skipped_missing']}")
            print(f"  Errors:                 {stats['errors']}")
            print(f"\nOutput File: {output_path}")
            print(f"File Size: {os.path.getsize(output_path)} bytes")
            print("\n✓ Test completed successfully!")
        else:
            print("✗ EXCEL POPULATION FAILED")
            print("=" * 80)
            print("\nCheck logs for details.")
        
        return success
        
    except Exception as e:
        print(f"\n✗ ERROR: {str(e)}")
        logger.error(f"Test failed: {str(e)}", exc_info=True)
        return False


if __name__ == "__main__":
    print("\n")
    success = test_excel_population()
    print("\n")
    
    if success:
        sys.exit(0)
    else:
        sys.exit(1)
