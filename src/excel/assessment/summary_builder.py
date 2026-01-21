"""
Summary table builder for Assessment sheet.
"""
import logging
from typing import Dict, Any, Optional
from openpyxl.worksheet.worksheet import Worksheet
from openpyxl.utils import get_column_letter
from .border_styles import STANDARD_BORDER, BOLD_FONT


logger = logging.getLogger("insurance_claim_processor")


class SummaryBuilder:
    """Handles summary table population with references to other tables."""
    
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

    def get_cell_address_for_label(
        self,
        sheet: Worksheet,
        label_text: str,
        anchor_row: int,
        search_range: int = 20
    ) -> Optional[str]:
        """
        Find the cell address (e.g., 'E15') for a specific label within the summary table.
        
        Args:
            sheet: Excel worksheet
            label_text: Label to search for (e.g., "Total Spare Parts")
            anchor_row: Starting row for search
            search_range: Number of rows to search
            
        Returns:
            Cell address string (e.g., "F10") or None
        """
        for row in sheet.iter_rows(min_row=anchor_row, max_row=anchor_row + search_range):
            for cell in row:
                if cell.value and label_text.upper() in str(cell.value).upper():
                    # Assuming value is always in the next column
                    value_cell = sheet.cell(row=cell.row, column=cell.column + 1)
                    return value_cell.coordinate  # Returns e.g., "F10"
        return None
    
    def populate_summary_field(
        self,
        sheet: Worksheet,
        label_text: str,
        cell_reference: str,
        anchor_row: int,
        search_range: int = 20
    ) -> bool:
        """
        Populate a single summary field with a formula reference.
        
        Args:
            sheet: Excel worksheet
            label_text: Label to search for
            cell_reference: Cell reference to link to
            anchor_row: Starting row for search
            search_range: Number of rows to search
            
        Returns:
            True if populated successfully
        """
        for row in sheet.iter_rows(min_row=anchor_row, max_row=anchor_row + search_range):
            for cell in row:
                if cell.value and label_text.upper() in str(cell.value).upper():
                    # Found the label, put formula in next column
                    value_cell = sheet.cell(row=cell.row, column=cell.column + 1)
                    value_cell.value = f"={cell_reference}"
                    value_cell.border = STANDARD_BORDER
                    value_cell.font = BOLD_FONT
                    logger.info(f"✓ Summary: {label_text} = {cell_reference}")
                    return True
        
        logger.warning(f"Could not find label '{label_text}' in summary table")
        return False
    
    def populate_summary_value(
        self,
        sheet: Worksheet,
        label_text: str,
        value: Any,
        anchor_row: int,
        search_range: int = 20
    ) -> bool:
        """
        Populate a single summary field with a direct value.
        
        Args:
            sheet: Excel worksheet
            label_text: Label to search for
            value: Direct value to populate
            anchor_row: Starting row for search
            search_range: Number of rows to search
            
        Returns:
            True if populated successfully
        """
        for row in sheet.iter_rows(min_row=anchor_row, max_row=anchor_row + search_range):
            for cell in row:
                if cell.value and label_text.upper() in str(cell.value).upper():
                    # Found the label, put value in next column
                    value_cell = sheet.cell(row=cell.row, column=cell.column + 1)
                    value_cell.value = value
                    value_cell.border = STANDARD_BORDER
                    value_cell.font = BOLD_FONT
                    logger.info(f"✓ Summary: {label_text} = {value}")
                    return True
        
        logger.warning(f"Could not find label '{label_text}' in summary table")
        return False

    def populate_summary_formula(
        self,
        sheet: Worksheet,
        label_text: str,
        formula_str: str,
        anchor_row: int,
        search_range: int = 20
    ) -> bool:
        """
        Populate a single summary field with a formula string.
        
        Args:
            sheet: Excel worksheet
            label_text: Label to search for
            formula_str: Formula string (e.g., "=F10+F12-F14")
            anchor_row: Starting row for search
            search_range: Number of rows to search
            
        Returns:
            True if populated successfully
        """
        for row in sheet.iter_rows(min_row=anchor_row, max_row=anchor_row + search_range):
            for cell in row:
                if cell.value and label_text.upper() in str(cell.value).upper():
                    value_cell = sheet.cell(row=cell.row, column=cell.column + 1)
                    value_cell.value = formula_str
                    value_cell.border = STANDARD_BORDER
                    value_cell.font = BOLD_FONT
                    logger.info(f"✓ Summary: {label_text} set to formula {formula_str}")
                    return True
        
        logger.warning(f"Could not find label '{label_text}' for formula")
        return False

    def populate_summary_table(
        self,
        sheet: Worksheet,
        excel_mapping: Dict[str, Any],
        spare_parts_total_cell: Optional[str] = None,
        labour_total_cell: Optional[str] = None,
        less_excess_value: Optional[float] = None
    ):
        """
        Populate the summary table with references to spare parts and labour totals.
        Handles Net Assessment calculation: Spare + Labour - Net Assessment.
        """
        try:
            summary_config = excel_mapping.get("assessment_sheet", {}).get("summary_of_assessment")
            if not summary_config:
                logger.warning("No summary table configuration found")
                return
            
            # Find anchor row
            anchor_text = summary_config.get("anchor_text")
            anchor_row = self.find_anchor_row(sheet, anchor_text)
            
            if not anchor_row:
                logger.warning(f"Could not find anchor for summary table: {anchor_text}")
                return
            
            columns = summary_config.get("columns", {})
            
            # 1. Populate Total Spare Parts
            if "total_spare_parts" in columns and spare_parts_total_cell:
                label_text = columns["total_spare_parts"]
                self.populate_summary_field(
                    sheet, label_text, spare_parts_total_cell, anchor_row
                )
            
            # 2. Populate Total Labour Charges
            if "total_labour_charges" in columns and labour_total_cell:
                label_text = columns["total_labour_charges"]
                self.populate_summary_field(
                    sheet, label_text, labour_total_cell, anchor_row
                )
            
            # 3. Populate Less Excess (direct value)
            if "less_excess" in columns and less_excess_value is not None:
                label_text = columns["less_excess"]
                self.populate_summary_value(
                    sheet, label_text, less_excess_value, anchor_row
                )
            
            # 4. Handle Net Assessment Calculation
            # We need the actual Excel addresses of the cells we just populated/identified
            if "net_assessment" in columns:
                label_net_assessment = columns["net_assessment"]
                
                # Get cell addresses for Spare Parts and Labour within the Summary Table itself
                # (Because we want to sum the values appearing in the summary, not the source tables)
                addr_spare = self.get_cell_address_for_label(
                    sheet, columns["total_spare_parts"], anchor_row
                )
                addr_labour = self.get_cell_address_for_label(
                    sheet, columns["total_labour_charges"], anchor_row
                )
                addr_excess = self.get_cell_address_for_label(
                    sheet, columns["less_excess"], anchor_row
                )
                
                # Construct formula: Spare + Labour - Excess
                # Note: Your request said "subtract net assessment", but based on standard insurance logic
                # and your variable 'less_excess_value', this calculation is usually Spare + Labour - Excess = Net Assessment.
                # If you literally meant (Spare + Labour - Previous Net Assessment), you would need the previous value.
                # Assuming standard flow: Net Assessment = Total Spare + Total Labour - Less Excess.
                
                if addr_spare and addr_labour:
                    if addr_excess:
                        # Scenario A: We have Excess -> Calculate Net Assessment
                        formula = f"={addr_spare}+{addr_labour}-{addr_excess}"
                        self.populate_summary_formula(sheet, label_net_assessment, formula, anchor_row)
                    else:
                        # Scenario B: No Excess value found -> Simple Sum
                        formula = f"={addr_spare}+{addr_labour}"
                        self.populate_summary_formula(sheet, label_net_assessment, formula, anchor_row)
                else:
                    logger.warning("Could not locate Spare or Labour addresses for Net Assessment formula")
            
            logger.info("✓ Summary table populated")
            
        except Exception as e:
            logger.error(f"Error populating summary table: {str(e)}", exc_info=True)
    
    def populate_estimation_summary_table(
        self,
        sheet: Worksheet,
        excel_mapping: Dict[str, Any],
        spare_parts_estimated_total: Optional[str] = None,
        labour_estimated_total: Optional[str] = None
    ):
        """
        Populate the estimation summary table with references to spare parts and labour estimated totals.
        
        Args:
            sheet: Excel worksheet
            excel_mapping: Excel mapping configuration
            spare_parts_estimated_total: Cell reference for spare parts estimated total (e.g., 'E20')
            labour_estimated_total: Cell reference for labour estimated total (e.g., 'E35')
        """
        try:
            summary_config = excel_mapping.get("assessment_sheet", {}).get("summary_of_estimation")
            if not summary_config:
                logger.warning("No estimation summary table configuration found")
                return
            
            # Find anchor row
            anchor_text = summary_config.get("anchor_text")
            anchor_row = self.find_anchor_row(sheet, anchor_text)
            
            if not anchor_row:
                logger.warning(f"Could not find anchor for estimation summary table: {anchor_text}")
                return
            
            columns = summary_config.get("columns", {})
            
            # 1. Populate Total Spare Parts Estimation
            if "total_spare_parts_estimation" in columns and spare_parts_estimated_total:
                label_text = columns["total_spare_parts_estimation"]
                self.populate_summary_field(
                    sheet, label_text, spare_parts_estimated_total, anchor_row
                )
            
            # 2. Populate Total Labour Charges Estimation
            if "total_labour_charges_estimation" in columns and labour_estimated_total:
                label_text = columns["total_labour_charges_estimation"]
                self.populate_summary_field(
                    sheet, label_text, labour_estimated_total, anchor_row
                )
            
            # 3. Calculate Net Estimation (Spare + Labour)
            if "net_estimation" in columns:  # Note: mapping uses 'net_estimation' key
                label_net_estimation = columns["net_estimation"]
                
                # Get cell addresses within the Estimation Summary Table
                addr_spare_est = self.get_cell_address_for_label(
                    sheet, columns["total_spare_parts_estimation"], anchor_row
                )
                addr_labour_est = self.get_cell_address_for_label(
                    sheet, columns["total_labour_charges_estimation"], anchor_row
                )
                
                if addr_spare_est and addr_labour_est:
                    # Net Estimation = Total Spare Estimation + Total Labour Estimation
                    formula = f"={addr_spare_est}+{addr_labour_est}"
                    self.populate_summary_formula(sheet, label_net_estimation, formula, anchor_row)
                else:
                    logger.warning("Could not locate Spare or Labour estimation addresses for Net Estimation formula")
            
            logger.info("✓ Estimation summary table populated")
            
        except Exception as e:
            logger.error(f"Error populating estimation summary table: {str(e)}", exc_info=True)
            
            
    def populate_gst_summary_table(
        self,
        sheet: Worksheet,
        excel_mapping: Dict[str, Any],
        spare_parts_gst_total: Optional[str],
        labour_gst_total: Optional[str]
    ):
        try:
            summary_config = excel_mapping.get("assessment_sheet", {}).get("gst_summary")
            if not summary_config:
                logger.warning("No GST summary configuration found")
                return
            
            anchor_text = summary_config.get("anchor_text")
            anchor_row = self.find_anchor_row(sheet, anchor_text)
            if not anchor_row:
                logger.warning(f"Could not find GST summary anchor: {anchor_text}")
                return
            
            columns = summary_config.get("columns", {})
            
            # 1. Total Spare GST
            if "total_spare_parts_gst" in columns and spare_parts_gst_total:
                self.populate_summary_field(
                    sheet,
                    columns["total_spare_parts_gst"],
                    spare_parts_gst_total,
                    anchor_row
                )
            
            # 2. Total Labour GST
            if "total_labour_charges_gst" in columns and labour_gst_total:
                self.populate_summary_field(
                    sheet,
                    columns["total_labour_charges_gst"],
                    labour_gst_total,
                    anchor_row
                )
            
            # 3. Net GST
            if "net_gst" in columns:
                addr_spare = self.get_cell_address_for_label(
                    sheet, columns["total_spare_parts_gst"], anchor_row
                )
                addr_labour = self.get_cell_address_for_label(
                    sheet, columns["total_labour_charges_gst"], anchor_row
                )
                
                if addr_spare and addr_labour:
                    formula = f"={addr_spare}+{addr_labour}"
                    self.populate_summary_formula(
                        sheet, columns["net_gst"], formula, anchor_row
                    )
                else:
                    logger.warning("Could not find GST component cells for net GST calculation")
            
            logger.info("✓ GST summary table populated")
        
        except Exception as e:
            logger.error(f"Error populating GST summary table: {str(e)}", exc_info=True)
            