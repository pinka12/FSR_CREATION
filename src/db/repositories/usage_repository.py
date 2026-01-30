"""
Usage repository for MongoDB operations.
Handles usage tracking and rate limiting.
"""

import logging
from typing import Optional
from datetime import datetime
from bson import ObjectId
from ..models.usage import Usage
from .base_repository import BaseRepository
from ..config import SecurityConfig

logger = logging.getLogger("insurance_claim_processor")


class UsageRepository(BaseRepository):
    """Repository for Usage collection operations."""
    
    def __init__(self):
        super().__init__("usage", Usage)
    
    def create_usage_for_user(self, user_id: str, requests_limit: Optional[int] = None) -> Optional[Usage]:
        """
        Create usage tracking for a user.
        
        Args:
            user_id: User ID
            requests_limit: Optional custom request limit (uses default if not provided)
        
        Returns:
            Created Usage instance or None on failure
        """
        try:
            if not ObjectId.is_valid(user_id):
                raise ValueError(f"Invalid user_id: {user_id}")
            
            # Check if usage already exists
            existing = self.find_by_user_id(user_id)
            if existing:
                logger.warning(f"Usage already exists for user: {user_id}")
                return existing
            
            # Create usage model
            usage = Usage(
                user_id=ObjectId(user_id),
                requests_made=0,
                requests_limit=requests_limit or SecurityConfig.DEFAULT_REQUEST_LIMIT,
                last_reset_at=datetime.utcnow()
            )
            
            # Insert to database
            usage_id = self.create(usage)
            
            if usage_id:
                usage.id = usage_id
                logger.info(f"✓ Created usage tracking for user: {user_id}")
                return usage
            
            return None
            
        except Exception as e:
            logger.error(f"Error creating usage: {e}", exc_info=True)
            return None
    
    def find_by_user_id(self, user_id: str) -> Optional[Usage]:
        """
        Find usage by user ID.
        
        Args:
            user_id: User ID
        
        Returns:
            Usage instance or None if not found
        """
        if not ObjectId.is_valid(user_id):
            return None
        
        return self.find_one({"user_id": ObjectId(user_id)})
    
    def increment_usage(self, user_id: str, count: int = 1) -> bool:
        """
        Increment usage counter for a user.
        
        Args:
            user_id: User ID
            count: Number to increment by
        
        Returns:
            True if incremented, False otherwise
        """
        try:
            if not ObjectId.is_valid(user_id):
                return False
            
            result = self.collection.update_one(
                {"user_id": ObjectId(user_id), "is_deleted": False},
                {
                    "$inc": {"requests_made": count},
                    "$set": {"updated_at": datetime.utcnow()}
                }
            )
            
            if result.modified_count > 0:
                logger.debug(f"✓ Incremented usage for user: {user_id} by {count}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error incrementing usage: {e}", exc_info=True)
            return False
    
    def reset_usage(self, user_id: str) -> bool:
        """
        Reset usage counter for a user.
        
        Args:
            user_id: User ID
        
        Returns:
            True if reset, False otherwise
        """
        if not ObjectId.is_valid(user_id):
            return False
        
        return self.update_by_id(
            user_id,
            {
                "requests_made": 0,
                "last_reset_at": datetime.utcnow()
            }
        )
    
    def check_and_reset_if_needed(self, user_id: str) -> Optional[Usage]:
        """
        Check if usage should be reset and reset if needed.
        
        Args:
            user_id: User ID
        
        Returns:
            Updated Usage instance or None
        """
        usage = self.find_by_user_id(user_id)
        
        if not usage:
            logger.warning(f"Usage not found for user: {user_id}")
            return None
        
        if usage.should_reset(SecurityConfig.USAGE_RESET_INTERVAL_HOURS):
            logger.info(f"Resetting usage for user: {user_id}")
            self.reset_usage(user_id)
            return self.find_by_user_id(user_id)
        
        return usage
    
    def is_limit_exceeded(self, user_id: str) -> bool:
        """
        Check if user has exceeded their usage limit.
        
        Args:
            user_id: User ID
        
        Returns:
            True if limit exceeded, False otherwise
        """
        # Check and reset if needed
        usage = self.check_and_reset_if_needed(user_id)
        
        if not usage:
            logger.warning(f"Cannot check usage limit: Usage not found for user {user_id}")
            return True  # Block if we can't determine usage
        
        return usage.is_limit_exceeded()
    
    def get_remaining_requests(self, user_id: str) -> int:
        """
        Get remaining requests for a user.
        
        Args:
            user_id: User ID
        
        Returns:
            Number of remaining requests
        """
        usage = self.check_and_reset_if_needed(user_id)
        
        if not usage:
            return 0
        
        return usage.remaining_requests()
    
    def update_limit(self, user_id: str, new_limit: int) -> bool:
        """
        Update request limit for a user.
        
        Args:
            user_id: User ID
            new_limit: New request limit
        
        Returns:
            True if updated, False otherwise
        """
        if not ObjectId.is_valid(user_id):
            return False
        
        return self.update_by_id(user_id, {"requests_limit": new_limit})
