"""
Document category definitions and management.
"""

from enum import Enum
from typing import Dict, List


class DocumentCategory(Enum):
    """Enum for document categories."""
    
    CLAIM_FORM = "CLAIM_FORM"
    DRIVING_LICENSE = "DRIVING_LICENSE"
    ESTIMATE_BILL = "ESTIMATE_BILL"
    RC = "RC"
    POLICY = "POLICY"
    FINAL_INVOICE = "FINAL_INVOICE"
    
    @classmethod
    def get_display_names(cls) -> Dict[str, str]:
        """Get display-friendly names for categories."""
        return {
            cls.CLAIM_FORM.value: "Claim Form",
            cls.DRIVING_LICENSE.value: "Driving License",
            cls.RC.value: "RC (Registration Certificate)",
            cls.POLICY.value: "Policy Document",
            cls.ESTIMATE_BILL.value: "Estimate Bill",
            cls.FINAL_INVOICE.value: "Final Invoice"
        }
    
    @classmethod
    def get_allowed_formats(cls, category: str) -> List[str]:
        """Get allowed file formats for each category."""
        # All categories now support PDF and common image formats
        return ['.pdf', '.png', '.jpg', '.jpeg']
    
    @classmethod
    def get_all_categories(cls) -> List[str]:
        """Get all category values."""
        return [cat.value for cat in cls]


class DocumentCategoryManager:
    """Manages document categories and their configurations."""
    
    def __init__(self):
        """Initialize category manager."""
        self.categories = DocumentCategory
    
    def get_category_display_name(self, category: str) -> str:
        """Get display name for category."""
        display_names = self.categories.get_display_names()
        return display_names.get(category, category)
    
    def get_allowed_formats(self, category: str) -> List[str]:
        """Get allowed file formats for category."""
        return self.categories.get_allowed_formats(category)
    
    def get_category_prompt(self, category: str) -> str:
        """Get custom prompt for category."""
        prompts = self.categories.get_category_prompts()
        return prompts.get(category, "")
    
    def is_valid_category(self, category: str) -> bool:
        """Check if category is valid."""
        return category in self.categories.get_all_categories()
    
    def get_all_categories_with_names(self) -> Dict[str, str]:
        """Get all categories with their display names."""
        return self.categories.get_display_names()
