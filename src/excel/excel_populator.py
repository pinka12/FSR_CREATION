"""
Excel Populator Service
Facade module for anchor-based Excel population.
This module delegates work to specialized populators that resolve
template anchors dynamically instead of using hardcoded cell coordinates.
"""

from typing import Dict, Any, Optional, Tuple
from datetime import datetime

from .particulars_populator import ParticularsPopulator
from .assessment_populator import AssessmentPopulator


class ExcelPopulator:
    """
    Anchor-based Excel populator that combines Particulars and Assessment population.

    This class exposes a stable API while delegating all layout resolution
    to anchor-aware populators.
    """

    def __init__(
        self,
        template_path: str,
        canonical_mapping_path: str,
        excel_mapping_path: str,
        sheet_name: str = "Particulars",
        canonical_mapping_assessment_path: Optional[str] = None,
        excel_mapping_assessment_path: Optional[str] = None
    ):
        """
        Initialize Excel populator.

        Args:
            template_path: Path to Excel template file
            canonical_mapping_path: Path to canonical field mapping JSON (for Particulars)
            excel_mapping_path: Path to Excel cell mapping JSON (for Particulars)
            sheet_name: Name of the Particulars sheet (default: "Particulars")
            canonical_mapping_assessment_path: Path to assessment canonical mapping JSON
            excel_mapping_assessment_path: Path to assessment Excel cell mapping JSON
        """

        # Initialize Particulars populator
        self.particulars_populator = ParticularsPopulator(
            template_path=template_path,
            canonical_mapping_path=canonical_mapping_path,
            excel_mapping_path=excel_mapping_path,
            sheet_name=sheet_name
        )

        # Initialize Assessment populator if mapping provided
        self.assessment_populator = None
        if canonical_mapping_assessment_path and excel_mapping_assessment_path:
            self.assessment_populator = AssessmentPopulator(
                template_path=template_path,
                canonical_mapping_assessment_path=canonical_mapping_assessment_path,
                excel_mapping_path=excel_mapping_assessment_path
            )

        # References for observability / debugging
        self.template_path = template_path
        self.sheet_name = sheet_name
        self.stats = {}
    
    def has_particulars_populator(self) -> bool:
        """Check if Particulars populator is available."""
        return self.particulars_populator is not None
    
    def has_assessment_populator(self) -> bool:
        """Check if Assessment populator is available."""
        return self.assessment_populator is not None

    def populate(
        self,
        extracted_data: Dict[str, Any],
        output_path: str
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        Populate Particulars sheet using anchor-based resolution.

        Args:
            extracted_data: Dictionary containing claim data
            output_path: Path to save populated Excel file

        Returns:
            Tuple of (success: bool, stats: dict)
        """
        success, stats = self.particulars_populator.populate(
            extracted_data=extracted_data,
            output_path=output_path
        )
        self.stats = stats
        return success, stats

    def populate_assessment_sheet(
        self,
        extracted_data: Dict[str, Any],
        output_path: str
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        Populate Assessment sheet using dynamic, anchor-based tables.

        Args:
            extracted_data: Dictionary containing invoice / bill data
            output_path: Path to save populated Excel file

        Returns:
            Tuple of (success: bool, stats: dict)
        """
        if not self.assessment_populator:
            raise ValueError(
                "Assessment populator not initialized. "
                "Please provide canonical_mapping_assessment_path."
            )

        success, stats = self.assessment_populator.populate(
            extracted_data=extracted_data,
            output_path=output_path
        )
        self.stats = stats
        return success, stats

    def populate_both_sheets(
        self,
        extracted_data: Dict[str, Any],
        output_path: str
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        Populate both Particulars and Assessment sheets in sequence.
        
        Args:
            extracted_data: Dictionary containing both claim and invoice data
            output_path: Path to save populated Excel file
            
        Returns:
            Tuple of (success: bool, combined_stats: dict)
        """
        combined_stats = {
            "particulars": {},
            "assessment": {},
            "overall_success": True
        }
        
        # Populate Particulars first
        if self.has_particulars_populator():
            success, stats = self.populate(extracted_data, output_path)
            combined_stats["particulars"] = stats
            combined_stats["overall_success"] = combined_stats["overall_success"] and success
        
        # Populate Assessment (will load existing file if Particulars was populated)
        if self.has_assessment_populator():
            success, stats = self.populate_assessment_sheet(extracted_data, output_path)
            combined_stats["assessment"] = stats
            combined_stats["overall_success"] = combined_stats["overall_success"] and success
        
        return combined_stats["overall_success"], combined_stats

    def populate_from_file(
        self,
        extracted_data_path: str,
        output_path: str
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        Populate Excel from extracted data JSON file using anchor-based mapping.

        Args:
            extracted_data_path: Path to extracted data JSON file
            output_path: Path to save populated Excel file

        Returns:
            Tuple of (success: bool, stats: dict)
        """
        success, stats = self.particulars_populator.populate_from_file(
            extracted_data_path=extracted_data_path,
            output_path=output_path
        )
        self.stats = stats
        return success, stats


def generate_output_filename(
    claim_id: Optional[str] = None,
    user_id: Optional[str] = None
) -> str:
    """
    Generate output filename for populated Excel.

    Args:
        claim_id: Optional claim identifier
        user_id: Optional user identifier

    Returns:
        Filename like "claim_CLM123_20260110_153045.xlsx"
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    if claim_id:
        return f"claim_{claim_id}_{timestamp}.xlsx"
    elif user_id:
        return f"claim_{user_id[:8]}_{timestamp}.xlsx"
    else:
        return f"claim_{timestamp}.xlsx"
