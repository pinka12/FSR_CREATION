"""
Formula and validation logic for Assessment tables.
"""
import logging
from typing import Dict, Any, Optional, List
from openpyxl.worksheet.worksheet import Worksheet
from openpyxl.worksheet.datavalidation import DataValidation
from .border_styles import STANDARD_BORDER, BOLD_FONT


logger = logging.getLogger("insurance_claim_processor")


class FormulaHandler:
    """Handles formulas, dropdowns, and calculated fields for Assessment tables."""
    
    # Default values
    DEFAULT_DEP_RATES = [0, 5, 10, 15, 25, 35, 40, 50]
    DEFAULT_GST_PERCENT = 18
    
    def add_depreciation_dropdown(
        self,
        sheet: Worksheet,
        column: str,
        start_row: int,
        num_rows: int,
        rates: Optional[List[float]] = None
    ):
        """
        Add depreciation rate dropdown to cells.
        
        Args:
            sheet: Excel worksheet
            column: Column letter (e.g., 'G')
            start_row: First data row
            num_rows: Number of rows
            rates: List of depreciation rates (default: [0, 5, 10, 15, 25, 35, 40, 50])
        """
        rates = rates or self.DEFAULT_DEP_RATES
        
        # Create data validation
        dv = DataValidation(
            type="list",
            formula1=f'"{",".join(map(str, rates))}"',
            allow_blank=True
        )
        sheet.add_data_validation(dv)
        
        # Apply to all rows
        for i in range(num_rows):
            row_num = start_row + i
            cell_ref = f"{column}{row_num}"
            dv.add(cell_ref)
            sheet[cell_ref] = 0  # Default value
            sheet[cell_ref].border = STANDARD_BORDER
    
    def add_dep_amount_formula(
        self,
        sheet: Worksheet,
        dep_col: str,
        assessed_col: str,
        rate_col: str,
        start_row: int,
        num_rows: int
    ):
        """
        Add dep_amount formula: assessed_cost * rate_of_dep / 100
        
        Args:
            sheet: Excel worksheet
            dep_col: Depreciation amount column
            assessed_col: Assessed cost column
            rate_col: Rate of depreciation column
            start_row: First data row
            num_rows: Number of rows
        """
        for i in range(num_rows):
            row_num = start_row + i
            cell_ref = f"{dep_col}{row_num}"
            sheet[cell_ref] = f"={assessed_col}{row_num}*{rate_col}{row_num}/100"
            sheet[cell_ref].border = STANDARD_BORDER
    
    def add_taxable_amount_formula(
        self,
        sheet: Worksheet,
        taxable_col: str,
        assessed_col: str,
        dep_col: str,
        start_row: int,
        num_rows: int
    ):
        """
        Add taxable_amount formula: assessed_cost - dep_amount
        
        Args:
            sheet: Excel worksheet
            taxable_col: Taxable amount column
            assessed_col: Assessed cost column
            dep_col: Depreciation amount column
            start_row: First data row
            num_rows: Number of rows
        """
        for i in range(num_rows):
            row_num = start_row + i
            cell_ref = f"{taxable_col}{row_num}"
            sheet[cell_ref] = f"={assessed_col}{row_num}-{dep_col}{row_num}"
            sheet[cell_ref].border = STANDARD_BORDER
    
    def add_gst_fields(
        self,
        sheet: Worksheet,
        gst_percent_col: str,
        gst_amount_col: str,
        taxable_col: str,
        start_row: int,
        num_rows: int,
        default_gst: Optional[float] = None
    ):
        """
        Add GST percent and amount formulas.
        
        Args:
            sheet: Excel worksheet
            gst_percent_col: GST percent column
            gst_amount_col: GST amount column
            taxable_col: Taxable amount column
            start_row: First data row
            num_rows: Number of rows
            default_gst: Default GST percentage (default: 18)
        """
        default_gst = default_gst or self.DEFAULT_GST_PERCENT
        
        for i in range(num_rows):
            row_num = start_row + i
            
            # Set GST percent
            gst_pct_cell = f"{gst_percent_col}{row_num}"
            sheet[gst_pct_cell] = default_gst
            sheet[gst_pct_cell].border = STANDARD_BORDER
            
            # Set GST amount formula
            gst_amt_cell = f"{gst_amount_col}{row_num}"
            sheet[gst_amt_cell] = f"={taxable_col}{row_num}*{gst_percent_col}{row_num}/100"
            sheet[gst_amt_cell].border = STANDARD_BORDER
    
    def add_final_amount_formula(
        self,
        sheet: Worksheet,
        final_col: str,
        taxable_col: str,
        gst_amount_col: str,
        start_row: int,
        num_rows: int,
        quantity_col: Optional[str] = None
    ):
        """
        Add final_amount formula: (taxable_amount + gst_amount) * quantity (if quantity_col provided)
        Otherwise: taxable_amount + gst_amount
        
        Args:
            sheet: Excel worksheet
            final_col: Final amount column
            taxable_col: Taxable amount column
            gst_amount_col: GST amount column
            start_row: First data row
            num_rows: Number of rows
            quantity_col: Optional quantity column (if provided, formula includes multiplication)
        """
        for i in range(num_rows):
            row_num = start_row + i
            cell_ref = f"{final_col}{row_num}"
            
            if quantity_col:
                # Formula with quantity: (taxable_amount + gst_amount) * quantity
                sheet[cell_ref] = f"=({taxable_col}{row_num}+{gst_amount_col}{row_num})*{quantity_col}{row_num}"
            else:
                # Formula without quantity: taxable_amount + gst_amount
                sheet[cell_ref] = f"={taxable_col}{row_num}+{gst_amount_col}{row_num}"
            
            sheet[cell_ref].border = STANDARD_BORDER
    
    def add_total_row(
        self,
        sheet: Worksheet,
        columns: Dict[str, str],
        start_row: int,
        num_rows: int
    ) -> tuple[Optional[str], Optional[str]]:
        """
        Add total row with SUM formulas.
        
        Args:
            sheet: Excel worksheet
            columns: Column mapping
            start_row: First data row
            num_rows: Number of data rows
            
        Returns:
            Tuple of (assessed_total_cell, estimated_total_cell)
        """
        total_row = start_row + num_rows
        
        # Add "Total" label
        if "description" in columns:
            total_desc_cell = f"{columns['description']}{total_row}"
            sheet[total_desc_cell] = "Total"
            sheet[total_desc_cell].font = BOLD_FONT
            sheet[total_desc_cell].border = STANDARD_BORDER
        
        # Add SUM formulas
        sum_columns = [
            'estimated_cost', 'assessed_cost', 'dep_amount',
            'taxable_amount', 'gst_amount', 'final_amount'
        ]
        
        final_amount_total_cell = None
        estimated_cost_total_cell = None
        
        for col_name in sum_columns:
            if col_name in columns:
                col_letter = columns[col_name]
                total_cell = f"{col_letter}{total_row}"
                sum_range = f"{col_letter}{start_row}:{col_letter}{start_row + num_rows - 1}"
                sheet[total_cell] = f"=SUM({sum_range})"
                sheet[total_cell].font = BOLD_FONT
                sheet[total_cell].border = STANDARD_BORDER
                
                if col_name == 'final_amount':
                    final_amount_total_cell = total_cell
                elif col_name == 'estimated_cost':
                    estimated_cost_total_cell = total_cell
        
        return final_amount_total_cell, estimated_cost_total_cell
    
    def add_all_formulas(
        self,
        sheet: Worksheet,
        columns: Dict[str, str],
        start_row: int,
        num_rows: int,
        auto_calculate_depreciation: bool = True
    ) -> Optional[str]:
        """
        Add all formulas and validations to table.
        
        Args:
            sheet: Excel worksheet
            columns: Column mapping from table config
            start_row: First data row
            num_rows: Number of rows
            auto_calculate_depreciation: If True, depreciation is pre-calculated but dropdown still added for manual override
            
        Returns:
            Cell reference of final_amount total (e.g., "L21")
        """
        try:
            # Always add depreciation dropdown (allows manual override of auto-calculated values)
            if "rate_of_dep" in columns:
                self.add_depreciation_dropdown(
                    sheet, columns["rate_of_dep"], start_row, num_rows
                )
            
            # Add depreciation amount formula
            if all(k in columns for k in ["dep_amount", "assessed_cost", "rate_of_dep"]):
                self.add_dep_amount_formula(
                    sheet,
                    columns["dep_amount"],
                    columns["assessed_cost"],
                    columns["rate_of_dep"],
                    start_row,
                    num_rows
                )
            
            # Add taxable amount formula
            if all(k in columns for k in ["taxable_amount", "assessed_cost", "dep_amount"]):
                self.add_taxable_amount_formula(
                    sheet,
                    columns["taxable_amount"],
                    columns["assessed_cost"],
                    columns["dep_amount"],
                    start_row,
                    num_rows
                )
            
            # Add GST fields
            if all(k in columns for k in ["gst_percent", "gst_amount", "taxable_amount"]):
                self.add_gst_fields(
                    sheet,
                    columns["gst_percent"],
                    columns["gst_amount"],
                    columns["taxable_amount"],
                    start_row,
                    num_rows
                )
            
            # Add final amount formula (with optional quantity multiplication)
            if all(k in columns for k in ["final_amount", "taxable_amount", "gst_amount"]):
                quantity_col = columns.get("quantity")  # Get quantity column if it exists
                self.add_final_amount_formula(
                    sheet,
                    columns["final_amount"],
                    columns["taxable_amount"],
                    columns["gst_amount"],
                    start_row,
                    num_rows,
                    quantity_col
                )
            
            # Add total row and return final_amount total cell
            return self.add_total_row(sheet, columns, start_row, num_rows)
            
        except Exception as e:
            logger.error(f"Error adding formulas: {str(e)}", exc_info=True)
            return None
