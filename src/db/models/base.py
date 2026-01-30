"""
Base model with common fields and methods for all MongoDB documents.
"""

from datetime import datetime
from typing import Optional, Dict, Any
from bson import ObjectId
from pydantic import BaseModel, Field, ConfigDict


class PyObjectId(ObjectId):
    """Custom ObjectId type for Pydantic."""
    
    @classmethod
    def __get_validators__(cls):
        yield cls.validate
    
    @classmethod
    def validate(cls, v, info):
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid ObjectId")
        return ObjectId(v)
    
    @classmethod
    def __get_pydantic_json_schema__(cls, field_schema):
        field_schema.update(type="string")


class BaseDBModel(BaseModel):
    """
    Base model for all MongoDB documents.
    Provides common fields and utility methods.
    """
    
    model_config = ConfigDict(
        populate_by_name=True,
        arbitrary_types_allowed=True,
        json_encoders={ObjectId: str}
    )
    
    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    is_deleted: bool = Field(default=False)
    
    def to_dict(self, exclude_none: bool = True) -> Dict[str, Any]:
        """
        Convert model to dictionary.
        
        Args:
            exclude_none: Exclude None values from dict
        
        Returns:
            Dictionary representation
        """
        data = self.model_dump(by_alias=True, exclude_none=exclude_none)
        
        # Convert ObjectId to string
        if "_id" in data and data["_id"]:
            data["_id"] = str(data["_id"])
        
        return data
    
    def to_mongo_dict(self, exclude_none: bool = True) -> Dict[str, Any]:
        """
        Convert model to MongoDB document format.
        
        Args:
            exclude_none: Exclude None values from dict
        
        Returns:
            MongoDB document format
        """
        data = self.model_dump(by_alias=True, exclude_none=exclude_none)
        
        # Remove _id if it's None (let MongoDB generate it)
        if "_id" in data and data["_id"] is None:
            del data["_id"]
        
        return data
    
    @classmethod
    def from_mongo(cls, data: Dict[str, Any]) -> Optional['BaseDBModel']:
        """
        Create model instance from MongoDB document.
        
        Args:
            data: MongoDB document
        
        Returns:
            Model instance or None
        """
        if not data:
            return None
        
        # Convert _id to string if present
        if "_id" in data and isinstance(data["_id"], ObjectId):
            data["_id"] = str(data["_id"])
        
        return cls(**data)
    
    def mark_updated(self):
        """Update the updated_at timestamp."""
        self.updated_at = datetime.utcnow()
    
    def soft_delete(self):
        """Mark document as deleted."""
        self.is_deleted = True
        self.mark_updated()
