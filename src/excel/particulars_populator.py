"""
Particulars Sheet Populator Service
Populates the Particulars sheet in Excel template with extracted claim data.
"""

import os
import json
import logging
from typing import Dict, Any, Optional, Tuple
from datetime import datetime
from openpyxl import load_workbook
from openpyxl.worksheet.worksheet import Worksheet
from openpyxl.utils import get_column_letter
from openpyxl.cell.cell import MergedCell
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet



logger = logging.getLogger("insurance_claim_processor")


class ParticularsPopulator:
    """Handles Particulars sheet population with extracted data."""
    
    def __init__(
        self,
        template_path: str,
        canonical_mapping_path: str,
        excel_mapping_path: str,
        sheet_name: str = "Particulars"
    ):
        """
        Initialize Particulars populator.
        
        Args:
            template_path: Path to Excel template file
            canonical_mapping_path: Path to canonical mapping JSON
            excel_mapping_path: Path to Excel cell mapping JSON
            sheet_name: Name of the sheet to populate
        """
        self.template_path = template_path
        self.sheet_name = sheet_name
        
        # Load mappings
        self.canonical_mapping = self._load_json(canonical_mapping_path)
        self.excel_mapping = self._load_json(excel_mapping_path)
        
        # Statistics
        self.stats = {
            "total_fields": 0,
            "populated": 0,
            "skipped_na": 0,
            "skipped_missing": 0,
            "errors": 0
        }
        
    def _get_merged_range(self, sheet: Worksheet, cell):
        for merged_range in sheet.merged_cells.ranges:
            if cell.coordinate in merged_range:
                return merged_range
        return None
    
    
    def _load_json(self, path: str) -> Dict[str, Any]:
        """Load JSON file."""
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load {path}: {str(e)}")
            raise
    
    def _get_nested_value(self, data: Dict[str, Any], path: str) -> Optional[Any]:
        """
        Get value from nested dictionary using dot notation.
        
        Args:
            data: Dictionary to search
            path: Dot-separated path (e.g., "rc_details.chassis_no")
            
        Returns:
            Value or None if not found
        """
        keys = path.split('.')
        value = data
        
        try:
            for key in keys:
                if isinstance(value, dict):
                    value = value.get(key)
                else:
                    return None
            return value
        except (KeyError, TypeError):
            return None
    
    def _find_anchor_cell(self, sheet: Worksheet, anchor_text: str):
        """
        Find anchor text and return the first writable cell to the RIGHT.
        Fully merge-safe.
        """
        anchor_upper = anchor_text.upper()

        for row in sheet.iter_rows():
            for cell in row:
                if cell.value and anchor_upper in str(cell.value).upper():
                    merged_range = self._get_merged_range(sheet, cell)

                    # Decide starting column
                    if merged_range:
                        col = merged_range.max_col + 1
                    else:
                        col = cell.column + 1

                    row_idx = cell.row
                    max_col = sheet.max_column + 10  # safety buffer

                    while col <= max_col:
                        candidate = sheet.cell(row=row_idx, column=col)

                        # 🚨 CRITICAL CHECK
                        if isinstance(candidate, MergedCell):
                            col += 1
                            continue

                        logger.debug(
                            f"Found anchor '{anchor_text}' at {cell.coordinate}, "
                            f"resolved target cell: {candidate.coordinate}"
                        )
                        return candidate

                    logger.error(
                        f"Anchor '{anchor_text}' found at {cell.coordinate} "
                        f"but no writable cell to the right"
                    )
                    return None

        logger.warning(f"Anchor text '{anchor_text}' not found in sheet")
        return None

    
    def _resolve_cell(self, sheet: Worksheet, extracted_field_path: str):
        excel_field_path = self.canonical_mapping.get("mappings", {}).get(extracted_field_path)
        if not excel_field_path:
            return None

        try:
            section, field = excel_field_path.split('.', 1)
        except ValueError:
            logger.warning(f"Invalid excel field path: {excel_field_path}")
            return None

        mapping_value = self.excel_mapping.get(section, {}).get(field)
        if not mapping_value:
            return None

        # Anchor-based mapping ONLY
        if isinstance(mapping_value, dict) and "anchor" in mapping_value:
            return self._find_anchor_cell(sheet, mapping_value["anchor"])

        # 🚫 hardcoded cells are no longer supported
        logger.error(
            f"Hardcoded cell mapping detected for {section}.{field}. "
            f"This is no longer supported."
        )
        return None

    
    def populate(
        self,
        extracted_data: Dict[str, Any],
        output_path: str
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        Populate Particulars sheet with extracted data.
        
        Args:
            extracted_data: Dictionary containing claim data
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
                "errors": 0
            }
            
            # Load template
            logger.info(f"Loading template: {self.template_path}")
            workbook = load_workbook(self.template_path)
            
            if self.sheet_name not in workbook.sheetnames:
                raise ValueError(f"Sheet '{self.sheet_name}' not found in template")
            
            sheet = workbook[self.sheet_name]
            logger.info(f"Working on sheet: {self.sheet_name}")
            
            # Process all mapped fields
            canonical_mappings = self.canonical_mapping.get("mappings", {})
            self.stats["total_fields"] = len(canonical_mappings)
            
            for extracted_field_path in canonical_mappings.keys():
                # Get value from extracted data
                value = self._get_nested_value(extracted_data, extracted_field_path)
                
                # Get cell coordinate (pass sheet for anchor resolution)
                target_cell = self._resolve_cell(sheet, extracted_field_path)

                if not target_cell:
                    self.stats["skipped_missing"] += 1
                    continue

                try:
                    target_cell.value = value
                    logger.debug(
                        f"✓ {target_cell.coordinate} = {value} "
                        f"(from {extracted_field_path})"
                    )
                    self.stats["populated"] += 1

                except Exception as e:
                    logger.error(
                        f"Error writing to {target_cell.coordinate}: {str(e)}"
                    )
                    self.stats["errors"] += 1

            
            # Save workbook
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            workbook.save(output_path)
            logger.info(f"✓ Excel saved: {output_path}")
            
            # Log summary
            logger.info(f"Population Summary:")
            logger.info(f"  Total fields: {self.stats['total_fields']}")
            logger.info(f"  Populated: {self.stats['populated']}")
            logger.info(f"  Skipped (missing data): {self.stats['skipped_missing']}")
            logger.info(f"  Errors: {self.stats['errors']}")
            
            return True, self.stats
            
        except Exception as e:
            logger.error(f"Failed to populate Particulars sheet: {str(e)}", exc_info=True)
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
        extracted_data = self._load_json(extracted_data_path)
        return self.populate(extracted_data, output_path)
