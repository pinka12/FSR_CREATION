"""
Assessment Sheet Populator Service
Populates the Assessment sheet in Excel template with invoice/bill data (dynamic tables).

This is the main orchestrator that coordinates table population and summary generation.
Delegates specific tasks to specialized modules:
- TablePopulator: Handles dynamic table creation and data insertion
- SummaryBuilder: Creates summary tables with cross-references
- FormulaHandler: Adds formulas, dropdowns, and calculations
- DataAccessor: Accesses nested data from extracted JSON
"""

import os
import logging
from typing import Dict, Any, Tuple
from openpyxl import load_workbook

from .assessment import TablePopulator, SummaryBuilder, STANDARD_BORDER
from .utils import DataAccessor, load_json


logger = logging.getLogger("insurance_claim_processor")


class AssessmentPopulator:
    """Handles Assessment sheet population with invoice data."""
    
    def __init__(
        self,
        template_path: str,
        canonical_mapping_assessment_path: str,
        excel_mapping_path: str
    ):
        """
        Initialize Assessment populator.
        
        Args:
            template_path: Path to Excel template file
            canonical_mapping_assessment_path: Path to assessment sheet canonical mapping
            excel_mapping_path: Path to Excel cell mapping JSON
        """
        self.template_path = template_path
        
        # Load mappings
        self.canonical_mapping_assessment = load_json(canonical_mapping_assessment_path)
        self.excel_mapping = load_json(excel_mapping_path)
        
        # Initialize helpers
        self.table_populator = TablePopulator()
        self.summary_builder = SummaryBuilder()
        self.data_accessor = DataAccessor()
        
        # Statistics
        self.stats = {
            "total_fields": 0,
            "populated": 0,
            "skipped_na": 0,
            "skipped_missing": 0,
            "errors": 0,
            "tables_populated": 0,
            "rows_added": 0
        }
    
    def populate(
        self,
        extracted_data: Dict[str, Any],
        output_path: str
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        Populate Assessment sheet with invoice/bill data (dynamic tables).
        
        Args:
            extracted_data: Dictionary containing invoice data
            output_path: Path to save populated Excel file
            
        Returns:
            Tuple of (success: bool, stats: dict)
        """
        try:
            # Reset stats
            self.stats = {
                "total_fields": 0,
                "populated": 0,
                "skipped_na": 0,
                "skipped_missing": 0,
                "errors": 0,
                "tables_populated": 0,
                "rows_added": 0
            }
            
            # Load existing Excel file (already contains Particulars sheet)
            # If output_path doesn't exist yet, fall back to template
            if os.path.exists(output_path):
                logger.info(f"Loading existing Excel file: {output_path}")
                workbook = load_workbook(output_path)
            else:
                logger.info(f"Output file doesn't exist, loading template: {self.template_path}")
                workbook = load_workbook(self.template_path)
            
            # Get sheet name from mapping or use Assessment
            sheet_name = self.canonical_mapping_assessment.get("sheet_name", "Assessment")
            
            if sheet_name not in workbook.sheetnames:
                raise ValueError(f"Sheet '{sheet_name}' not found in template")
            
            sheet = workbook[sheet_name]
            logger.info(f"Working on sheet: {sheet_name}")
            
            # Populate fixed cells first
            fixed_cells = self.canonical_mapping_assessment.get("fixed_cells", {})
            for extracted_path, excel_path in fixed_cells.items():
                value = self.data_accessor.get_nested_value(extracted_data, extracted_path)
                if value:
                    # Parse excel_path to get section.field
                    try:
                        section, field = excel_path.split('.', 1)
                        cell_coord = self.excel_mapping.get(section, {}).get(field)
                        if cell_coord:
                            sheet[cell_coord] = value
                            sheet[cell_coord].border = STANDARD_BORDER
                            logger.debug(f"✓ Fixed cell {cell_coord} = {value}")
                            self.stats["populated"] += 1
                    except Exception as e:
                        logger.error(f"Error populating fixed cell: {str(e)}")
                        self.stats["errors"] += 1
            
            # Validate invoice_details (ESTIMATE) data exists - PRIMARY SOURCE
            if "invoice_details" not in extracted_data:
                logger.warning("No invoice_details (ESTIMATE_BILL) found in extracted data")
                return False, self.stats
            
            # Populate tables
            table_mappings = self.canonical_mapping_assessment.get("table_mappings", {})
            
            # Extract vehicle age for depreciation calculation
            vehicle_age = self.data_accessor.get_nested_value(
                extracted_data, "rc_details.vehicle_age"
            )

            # If not found, calculate from registration date and accident date
            if not vehicle_age:
                reg_date_str = self.data_accessor.get_nested_value(
                    extracted_data, "rc_details.date_of_registration"
                )
                # Extract accident date for accurate age calculation
                accident_date_str = self.data_accessor.get_nested_value(
                    extracted_data, "claim_summary.date_of_accident"
                )

                if reg_date_str:
                    from .assessment.date_utils import calculate_vehicle_age_in_months
                    # Pass both registration and accident dates
                    vehicle_age = calculate_vehicle_age_in_months(reg_date_str, accident_date_str)
                    if vehicle_age is not None:
                        if accident_date_str:
                            logger.info(
                                f"Calculated vehicle age from registration ({reg_date_str}) "
                                f"to accident date ({accident_date_str}): {vehicle_age} months"
                            )
                        else:
                            logger.info(
                                f"Calculated vehicle age from registration date ({reg_date_str}), "
                                f"no accident date available: {vehicle_age} months"
                            )

            # Fallback to default if still not available
            if not vehicle_age:
                vehicle_age = 60  # Default to 5 years (60 months)
                logger.warning(f"No registration date found, using default: {vehicle_age} months")

            logger.info(f"Using vehicle age: {vehicle_age} months for depreciation calculation")
            
            # Track total cells for summary
            spare_parts_assessed_total = None
            spare_parts_estimated_total = None
            labour_assessed_total = None
            labour_estimated_total = None
            spare_parts_gst_total = None
            labour_gst_total = None

            
            for table_name, table_config in table_mappings.items():
                logger.info(f"Processing table: {table_name}")
                
                # Get source data array
                source_array_path = table_config.get("source_array")
                data_array = self.data_accessor.get_nested_value(extracted_data, source_array_path)
                
                if not data_array or not isinstance(data_array, list):
                    logger.warning(f"No data found for {source_array_path}")
                    continue
                
                # Get target table config
                target_table_name = table_config.get("target_table").split('.')[-1]
                table_excel_config = self.excel_mapping.get("assessment_sheet", {}).get(target_table_name)
                
                if not table_excel_config:
                    logger.error(f"No Excel config for table: {target_table_name}")
                    self.stats["errors"] += 1
                    continue
                
                # Get invoice number from parent object for bill_s_no
                invoice_number = self.data_accessor.get_nested_value(extracted_data, "claim_summary.invoice_number")
                
                # Populate table using TablePopulator
                rows_added, assessed_total, estimated_total, gst_total = self.table_populator.populate_single_table(
                    sheet,
                    table_name,
                    table_config,
                    table_excel_config,
                    data_array,
                    invoice_number,
                    vehicle_age
                )
                
                self.stats["tables_populated"] += 1
                self.stats["rows_added"] += rows_added
                
                # Store total cell references for summary
                if table_name == "spare_parts":
                    spare_parts_assessed_total = assessed_total
                    spare_parts_estimated_total = estimated_total
                    spare_parts_gst_total = gst_total
                elif table_name == "labour_charges":
                    labour_assessed_total = assessed_total
                    labour_estimated_total = estimated_total
                    labour_gst_total = gst_total
            
            # Extract less_excess value from policy_details
            less_excess_value = self.data_accessor.get_nested_value(
                extracted_data, "policy_details.less_excess"
            )
            
            # Validate and convert less_excess to number
            try:
                if less_excess_value is not None:
                    # Try to convert to float
                    less_excess_value = float(str(less_excess_value).replace(',', '').strip())
                else:
                    less_excess_value = 0
            except (ValueError, TypeError):
                logger.warning(f"Could not convert less_excess value '{less_excess_value}' to number, using 0")
                less_excess_value = 0
            
            # Populate assessment summary table (final assessed amounts)
            self.summary_builder.populate_summary_table(
                sheet,
                self.excel_mapping,
                spare_parts_assessed_total,
                labour_assessed_total,
                less_excess_value
            )
            
            # Populate estimation summary table (estimated amounts)
            self.summary_builder.populate_estimation_summary_table(
                sheet,
                self.excel_mapping,
                spare_parts_estimated_total,
                labour_estimated_total
            )
            
            self.summary_builder.populate_gst_summary_table(
                sheet,
                self.excel_mapping,
                spare_parts_gst_total,
                labour_gst_total
            )

            # Capture GST summary metadata for database storage
            gst_summary = {
                "spare_parts_gst_total_cell": spare_parts_gst_total,
                "labour_gst_total_cell": labour_gst_total,
                "spare_parts_assessed_total_cell": spare_parts_assessed_total,
                "labour_assessed_total_cell": labour_assessed_total,
                "spare_parts_estimated_total_cell": spare_parts_estimated_total,
                "labour_estimated_total_cell": labour_estimated_total,
                "less_excess_value": less_excess_value
            }

            # Add GST summary to stats for retrieval
            self.stats["gst_summary"] = gst_summary

            # Save workbook
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            workbook.save(output_path)
            logger.info(f"✓ Assessment Excel saved: {output_path}")

            # Log summary
            logger.info(f"Assessment Population Summary:")
            logger.info(f"  Fixed cells populated: {self.stats['populated']}")
            logger.info(f"  Tables populated: {self.stats['tables_populated']}")
            logger.info(f"  Total rows added: {self.stats['rows_added']}")
            logger.info(f"  Errors: {self.stats['errors']}")
            logger.info(f"  GST Summary captured: {gst_summary}")

            return True, self.stats
            
        except Exception as e:
            logger.error(f"Failed to populate assessment sheet: {str(e)}", exc_info=True)
            return False, self.stats
    
    def populate_from_file(
        self,
        extracted_data_path: str,
        output_path: str
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        Populate Excel from JSON file.
        
        Args:
            extracted_data_path: Path to extracted data JSON file
            output_path: Path to save populated Excel file
            
        Returns:
            Tuple of (success: bool, stats: dict)
        """
        extracted_data = load_json(extracted_data_path)
        return self.populate(extracted_data, output_path)
