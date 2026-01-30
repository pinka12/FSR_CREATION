"""
Table population logic for Assessment sheet.
"""
import logging
from typing import Dict, Any, Optional, Tuple, List
from openpyxl.worksheet.worksheet import Worksheet
from .border_styles import STANDARD_BORDER
from .formula_handler import FormulaHandler
from .depreciation_calculator import DepreciationCalculator


logger = logging.getLogger("insurance_claim_processor")


class TablePopulator:
    """Handles dynamic table population for Assessment sheet."""
    
    def __init__(self):
        """Initialize table populator."""
        self.formula_handler = FormulaHandler()
    
    def find_anchor_row(self, sheet: Worksheet, anchor_text: str) -> Optional[int]:
        """
        Find row number containing anchor text.
        
        Args:
            sheet: Excel worksheet
            anchor_text: Text to search for
            
        Returns:
            Row number (1-based) or None if not found
        """
        for row in sheet.iter_rows():
            for cell in row:
                if cell.value and anchor_text.upper() in str(cell.value).upper():
                    logger.debug(f"Found anchor '{anchor_text}' at row {cell.row}")
                    return cell.row
        logger.warning(f"Anchor text '{anchor_text}' not found in sheet")
        return None
    
    def insert_table_rows(
        self,
        sheet: Worksheet,
        template_row: int,
        num_items: int
    ) -> int:
        """
        Insert additional rows for table data.
        
        Args:
            sheet: Excel worksheet
            template_row: Row number of template row
            num_items: Total number of items to populate
            
        Returns:
            Number of rows inserted
        """
        if num_items > 1:
            rows_to_insert = num_items - 1
            insert_position = template_row + 1  # Insert after template row
            logger.debug(f"Inserting {rows_to_insert} rows at position {insert_position}")
            sheet.insert_rows(insert_position, rows_to_insert)
            logger.info(f"✓ Inserted {rows_to_insert} rows")
            return rows_to_insert
        return 0
    
    def populate_table_data(
        self,
        sheet: Worksheet,
        data_array: List[Dict[str, Any]],
        columns: Dict[str, str],
        field_mappings: Dict[str, str],
        template_row: int,
        invoice_number: Optional[str] = None,
        vehicle_age: int = 0
    ) -> int:
        """
        Populate table rows with data.
        
        Args:
            sheet: Excel worksheet
            data_array: Array of data items to populate
            columns: Column mapping (field -> column letter)
            field_mappings: Field mappings (excel_field -> source_field)
            template_row: Starting row number for data
            invoice_number: Invoice number for bill_s_no field
            vehicle_age: Vehicle age in months (for depreciation calculation)
            
        Returns:
            Number of rows populated
        """
        rows_populated = 0
        
        for idx, item in enumerate(data_array, start=1):
            row_num = template_row + idx - 1
            
            # Populate sl_no
            if "sl_no" in columns:
                sl_no_cell = f"{columns['sl_no']}{row_num}"
                sheet[sl_no_cell] = idx
                sheet[sl_no_cell].border = STANDARD_BORDER
            
            # Track part_material for depreciation calculation
            part_material = None
            
            # Populate mapped fields (only input fields, not calculated ones)
            for excel_field, source_field in field_mappings.items():
                if excel_field not in columns:
                    continue

                # Get value from field mapping (no special handling needed - bill_s_no comes from final_invoice_serial_no)
                value = item.get(source_field)

                # Track part_material for depreciation
                if excel_field == "part_material":
                    part_material = value

                if value is not None:
                    cell_coord = f"{columns[excel_field]}{row_num}"
                    sheet[cell_coord] = value
                    sheet[cell_coord].border = STANDARD_BORDER
                    logger.debug(f"  ✓ {cell_coord} = {value} (field: {excel_field})")
            
            # Auto-calculate and set depreciation rate based on material
            if "rate_of_dep" in columns and part_material:
                dep_rate = DepreciationCalculator.get_depreciation_rate(
                    part_material, vehicle_age
                )
                dep_cell = f"{columns['rate_of_dep']}{row_num}"
                sheet[dep_cell] = dep_rate
                sheet[dep_cell].border = STANDARD_BORDER
                logger.info(f"  ✓ {dep_cell} = {dep_rate}% (material: {part_material})")
            
            rows_populated += 1
        
        return rows_populated
    
    def populate_single_table(
        self,
        sheet: Worksheet,
        table_name: str,
        table_config: Dict[str, Any],
        table_excel_config: Dict[str, Any],
        data_array: List[Dict[str, Any]],
        invoice_number: Optional[str] = None,
        vehicle_age: int = 0
    ) -> Tuple[int, Optional[str], Optional[str], Optional[str]]:
        """
        Populate a single table with data and formulas.
        
        Args:
            sheet: Excel worksheet
            table_name: Name of the table
            table_config: Table configuration from canonical mapping
            table_excel_config: Excel configuration for the table
            data_array: Array of data items
            invoice_number: Invoice number for reference
            vehicle_age: Vehicle age in months (for depreciation calculation)
            
        Returns:
            Tuple of (rows_added, final_amount_total_cell)
        """
        try:
            # Find anchor row
            anchor_text = table_excel_config.get("anchor_text")
            anchor_row = self.find_anchor_row(sheet, anchor_text)
            
            if not anchor_row:
                logger.error(f"Could not find anchor for table: {table_name}")
                return 0, None
            
            # Calculate data start row (template row)
            template_row = anchor_row + table_excel_config.get("data_start_offset", 2)
            columns = table_excel_config.get("columns", {})
            field_mappings = table_config.get("field_mappings", {})
            
            # Insert additional rows if needed
            num_items = len(data_array)
            self.insert_table_rows(sheet, template_row, num_items)
            
            # Populate data
            rows_added = self.populate_table_data(
                sheet,
                data_array,
                columns,
                field_mappings,
                template_row,
                invoice_number,
                vehicle_age
            )
            
            logger.info(f"✓ Populated {rows_added} rows in {table_name}")
            
            # Add formulas and formatting, get total cell references
            assessed_total, estimated_total = self.formula_handler.add_all_formulas(
                sheet, columns, template_row, num_items
            )
            # Find GST total cell if present
            gst_total_cell = None
            if "gst_amount" in columns:
                gst_col = columns["gst_amount"]
                total_row = template_row + num_items
                gst_total_cell = f"{gst_col}{total_row}"
            return rows_added, assessed_total, estimated_total, gst_total_cell
            
        except Exception as e:
            logger.error(f"Error populating table {table_name}: {str(e)}", exc_info=True)
            return 0, None
