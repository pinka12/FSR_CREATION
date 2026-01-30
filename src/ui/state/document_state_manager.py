"""
Document state manager for tracking uploaded documents by category.
"""

from typing import Dict, List, Optional
from src.docs.categories import DocumentCategory


class DocumentStateManager:
    """Manages document selection state for the UI."""
    
    def __init__(self):
        """Initialize document state."""
        self.documents_by_category: Dict[str, List[str]] = {
            cat: [] for cat in DocumentCategory.get_all_categories()
        }
        self.current_claim_id: Optional[str] = None
    
    def add_documents(self, category: str, file_paths: List[str]) -> None:
        """
        Add documents for a specific category.
        
        Args:
            category: Document category
            file_paths: List of file paths to add
        """
        self.documents_by_category[category] = list(file_paths)
    
    def get_documents(self, category: str) -> List[str]:
        """
        Get documents for a specific category.
        
        Args:
            category: Document category
            
        Returns:
            List of file paths for the category
        """
        return self.documents_by_category.get(category, [])
    
    def get_document_count(self, category: str) -> int:
        """
        Get count of documents for a specific category.
        
        Args:
            category: Document category
            
        Returns:
            Number of documents in the category
        """
        return len(self.documents_by_category.get(category, []))
    
    def has_documents(self) -> bool:
        """
        Check if any documents have been uploaded.
        
        Returns:
            True if at least one document exists
        """
        return any(files for files in self.documents_by_category.values() if files)
    
    def get_all_documents(self) -> Dict[str, List[str]]:
        """
        Get all documents across all categories.
        
        Returns:
            Dictionary mapping categories to file paths
        """
        return {
            category: files 
            for category, files in self.documents_by_category.items() 
            if files
        }
    
    def clear(self) -> None:
        """Clear all document selections."""
        self.documents_by_category = {
            cat: [] for cat in DocumentCategory.get_all_categories()
        }
        self.current_claim_id = None
    
    def set_claim_id(self, claim_id: Optional[str]) -> None:
        """
        Set the current claim ID.
        
        Args:
            claim_id: Claim identifier
        """
        self.current_claim_id = claim_id
    
    def get_claim_id(self) -> Optional[str]:
        """
        Get the current claim ID.
        
        Returns:
            Current claim ID or None
        """
        return self.current_claim_id
