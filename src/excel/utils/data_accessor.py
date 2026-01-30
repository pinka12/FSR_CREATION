"""
Data access utilities for nested dictionaries.
"""
from typing import Dict, Any, Optional


class DataAccessor:
    """Utility class for accessing nested dictionary data."""
    
    @staticmethod
    def get_nested_value(data: Dict[str, Any], path: str) -> Optional[Any]:
        """
        Get value from nested dictionary using dot notation.
        
        Args:
            data: Dictionary to search
            path: Dot-separated path (e.g., "invoice_details.invoice_number")
            
        Returns:
            Value or None if not found
        
        Examples:
            >>> data = {"user": {"name": "John", "age": 30}}
            >>> DataAccessor.get_nested_value(data, "user.name")
            'John'
            >>> DataAccessor.get_nested_value(data, "user.address")
            None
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
