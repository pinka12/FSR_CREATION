"""
Excel generation module.
Converts structured data to Excel files.
"""

import json
import os
from typing import Dict, Any, List, Optional, Tuple
import pandas as pd
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
import logging

from src.excel.excel_populator import ExcelPopulator, generate_output_filename

logger = logging.getLogger("insurance_claim_processor")


class ExcelGenerator:
    """Generates Excel files from structured data."""
    
    def generate_excel(
        self,
        data: List[Dict[str, Any]],
        output_path: str,
        sheet_name: str = "Data"
    ) -> str:
        """
        Generate Excel file from structured data.
        
        Args:
            data: List of dictionaries containing structured data from database
            output_path: Path where Excel file should be saved
            sheet_name: Name of the Excel sheet
        
        Returns:
            Path to generated Excel file
        
        Raises:
            ValueError: If data is empty or invalid
            Exception: If Excel generation fails
        """
        if not data:
            raise ValueError("No data to generate Excel")
        
        try:
            # Group records by category for better organization
            categories = {}
            for record in data:
                category = record.get('document_category', 'UNKNOWN')
                if category not in categories:
                    categories[category] = []
                
                # Parse JSON string to dict
                structured_data = json.loads(record['structured_data'])
                
                # Add metadata
                structured_data['_claim_id'] = record.get('claim_id', '')
                structured_data['_document_category'] = record.get('document_category', '')
                structured_data['_filename'] = record['filename']
                structured_data['_file_type'] = record['file_type']
                structured_data['_created_at'] = record['created_at']
                
                categories[category].append(structured_data)
            
            # If multiple categories exist, create multi-sheet Excel
            if len(categories) > 1:
                return self._generate_multi_category_excel(categories, output_path)
            
            # Single category or combined view
            records = []
            for record in data:
                structured_data = json.loads(record['structured_data'])
                structured_data['_claim_id'] = record.get('claim_id', '')
                structured_data['_document_category'] = record.get('document_category', '')
                structured_data['_filename'] = record['filename']
                structured_data['_file_type'] = record['file_type']
                structured_data['_created_at'] = record['created_at']
                records.append(structured_data)
            
            # Normalize nested JSON to flat structure
            df = pd.json_normalize(records)
            
            # Write to Excel
            df.to_excel(output_path, sheet_name=sheet_name, index=False, engine='openpyxl')
            
            # Auto-adjust column widths
            self._auto_adjust_columns(output_path, sheet_name)
            
            return output_path
        
        except Exception as e:
            raise Exception(f"Error generating Excel: {str(e)}")
    
    def _generate_multi_category_excel(
        self,
        categories: Dict[str, List[Dict[str, Any]]],
        output_path: str
    ) -> str:
        """
        Generate Excel file with one sheet per document category.
        
        Args:
            categories: Dictionary mapping category names to records
            output_path: Path where Excel file should be saved
        
        Returns:
            Path to generated Excel file
        """
        try:
            with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
                for category, records in categories.items():
                    # Clean category name for sheet name (max 31 chars, no special chars)
                    sheet_name = category.replace('_', ' ')[:31]
                    
                    # Normalize and write
                    df = pd.json_normalize(records)
                    df.to_excel(writer, sheet_name=sheet_name, index=False)
            
            # Auto-adjust all sheets
            for category in categories.keys():
                sheet_name = category.replace('_', ' ')[:31]
                self._auto_adjust_columns(output_path, sheet_name)
            
            return output_path
        
        except Exception as e:
            raise Exception(f"Error generating multi-category Excel: {str(e)}")
    
    def generate_multi_sheet_excel(
        self,
        data_dict: Dict[str, List[Dict[str, Any]]],
        output_path: str
    ) -> str:
        """
        Generate Excel file with multiple sheets.
        
        Args:
            data_dict: Dictionary mapping sheet names to data lists
            output_path: Path where Excel file should be saved
        
        Returns:
            Path to generated Excel file
        """
        if not data_dict:
            raise ValueError("No data to generate Excel")
        
        try:
            with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
                for sheet_name, records in data_dict.items():
                    # Convert records to list of structured data
                    processed_records = []
                    for record in records:
                        structured_data = json.loads(record['structured_data'])
                        structured_data['_filename'] = record['filename']
                        structured_data['_file_type'] = record['file_type']
                        structured_data['_created_at'] = record['created_at']
                        processed_records.append(structured_data)
                    
                    # Normalize and write
                    df = pd.json_normalize(processed_records)
                    df.to_excel(writer, sheet_name=sheet_name, index=False)
            
            # Auto-adjust all sheets
            for sheet_name in data_dict.keys():
                self._auto_adjust_columns(output_path, sheet_name)
            
            return output_path
        
        except Exception as e:
            raise Exception(f"Error generating multi-sheet Excel: {str(e)}")
    
    def _auto_adjust_columns(self, file_path: str, sheet_name: str):
        """
        Auto-adjust column widths in Excel file.
        
        Args:
            file_path: Path to Excel file
            sheet_name: Name of sheet to adjust
        """
        try:
            workbook = load_workbook(file_path)
            
            if sheet_name not in workbook.sheetnames:
                return
            
            worksheet = workbook[sheet_name]
            
            # Iterate through columns
            for column in worksheet.columns:
                max_length = 0
                column_letter = get_column_letter(column[0].column)
                
                for cell in column:
                    try:
                        if cell.value:
                            max_length = max(max_length, len(str(cell.value)))
                    except:
                        pass
                
                # Set column width (add some padding)
                adjusted_width = min(max_length + 2, 50)
                worksheet.column_dimensions[column_letter].width = adjusted_width
            
            workbook.save(file_path)
        
        except Exception as e:
            # Non-critical error, just log it
            print(f"Warning: Could not auto-adjust columns: {str(e)}")
    
    @staticmethod
    def generate_from_json(
        json_data: List[Dict[str, Any]],
        output_path: str,
        sheet_name: str = "Data"
    ) -> str:
        """
        Generate Excel directly from JSON data (without database records).
        
        Args:
            json_data: List of dictionaries
            output_path: Path where Excel file should be saved
            sheet_name: Name of the Excel sheet
        
        Returns:
            Path to generated Excel file
        """
        if not json_data:
            raise ValueError("No data to generate Excel")
        
        try:
            df = pd.json_normalize(json_data)
            df.to_excel(output_path, sheet_name=sheet_name, index=False, engine='openpyxl')
            
            # Auto-adjust columns
            generator = ExcelGenerator()
            generator._auto_adjust_columns(output_path, sheet_name)
            
            return output_path
        
        except Exception as e:
            raise Exception(f"Error generating Excel from JSON: {str(e)}")
    
    def generate_from_template(
        self,
        extracted_data: Dict[str, Any],
        output_dir: str,
        template_path: str = "template.xlsx",
        canonical_mapping_path: str = "src/excel/canonical_mapping.json",
        excel_mapping_path: str = "src/excel/excel_mapping_particulars.json",
        claim_id: Optional[str] = None,
        user_id: Optional[str] = None
    ) -> Tuple[bool, str, Dict[str, Any]]:
        """
        Generate Excel from template using extracted data and mappings.
        
        Args:
            extracted_data: Dictionary containing claim data
            output_dir: Directory to save output file
            template_path: Path to Excel template
            canonical_mapping_path: Path to canonical mapping JSON
            excel_mapping_path: Path to Excel cell mapping JSON
            claim_id: Optional claim identifier
            user_id: Optional user identifier
            
        Returns:
            Tuple of (success: bool, output_path: str, stats: dict)
        """
        try:
            # Initialize populator
            populator = ExcelPopulator(
                template_path=template_path,
                canonical_mapping_path=canonical_mapping_path,
                excel_mapping_path=excel_mapping_path,
                sheet_name="Particulars"
            )
            
            # Generate output filename
            output_filename = generate_output_filename(claim_id=claim_id, user_id=user_id)
            output_path = os.path.join(output_dir, output_filename)
            
            # Populate Excel
            logger.info(f"Generating Excel from template: {output_path}")
            success, stats = populator.populate(extracted_data, output_path)
            
            if success:
                logger.info(f"✓ Excel generated successfully: {output_path}")
            else:
                logger.error(f"✗ Excel generation failed")
            
            return success, output_path, stats
            
        except Exception as e:
            logger.error(f"Error generating Excel from template: {str(e)}", exc_info=True)
            return False, "", {"error": str(e)}
