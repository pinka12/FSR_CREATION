"""
Usage tracking model for MongoDB.
Tracks API usage and rate limiting per user.
"""

from datetime import datetime, timedelta
from typing import Optional
from pydantic import Field, field_validator
from .base import BaseDBModel, PyObjectId


class Usage(BaseDBModel):
    """
    Usage tracking model for rate limiting and quota management.
    
    Fields:
        user_id: Reference to user
        requests_made: Number of requests made in current period
        requests_limit: Maximum requests allowed per period
        last_reset_at: When the counter was last reset
    """
    
    user_id: PyObjectId = Field(..., description="Reference to user._id")
    requests_made: int = Field(default=0, ge=0, description="Requests made in current period")
    requests_limit: int = Field(default=100, ge=0, description="Maximum requests allowed")
    last_reset_at: datetime = Field(default_factory=datetime.utcnow, description="Last reset timestamp")
    
    @field_validator('user_id', mode='before')
    @classmethod
    def validate_user_id(cls, v):
        """Ensure user_id is ObjectId."""
        from bson import ObjectId
        if isinstance(v, str):
            return ObjectId(v)
        return v
    
    def increment_usage(self, count: int = 1):
        """
        Increment request count.
        
        Args:
            count: Number of requests to add (default: 1)
        """
        self.requests_made += count
        self.mark_updated()
    
    def reset_usage(self):
        """Reset usage counter for new period."""
        self.requests_made = 0
        self.last_reset_at = datetime.utcnow()
        self.mark_updated()
    
    def is_limit_exceeded(self) -> bool:
        """
        Check if usage limit is exceeded.
        
        Returns:
            True if limit exceeded, False otherwise
        """
        return self.requests_made >= self.requests_limit
    
    def remaining_requests(self) -> int:
        """
        Get remaining requests in current period.
        
        Returns:
            Number of remaining requests
        """
        return max(0, self.requests_limit - self.requests_made)
    
    def should_reset(self, reset_interval_hours: int = 24) -> bool:
        """
        Check if usage should be reset based on time interval.
        
        Args:
            reset_interval_hours: Hours between resets (default: 24)
        
        Returns:
            True if should reset, False otherwise
        """
        reset_time = self.last_reset_at + timedelta(hours=reset_interval_hours)
        return datetime.utcnow() >= reset_time
    
    def get_reset_time(self, reset_interval_hours: int = 24) -> datetime:
        """
        Get next reset time.
        
        Args:
            reset_interval_hours: Hours between resets
        
        Returns:
            Datetime of next reset
        """
        return self.last_reset_at + timedelta(hours=reset_interval_hours)
    
    class Config:
        json_schema_extra = {
            "example": {
                "user_id": "507f1f77bcf86cd799439011",
                "requests_made": 45,
                "requests_limit": 100,
                "last_reset_at": "2026-01-07T00:00:00Z"
            }
        }
