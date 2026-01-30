"""
User repository for MongoDB operations.
Handles user-specific database operations.
"""

import logging
from typing import Optional, List
from ..models.user import User
from .base_repository import BaseRepository

logger = logging.getLogger("insurance_claim_processor")


class UserRepository(BaseRepository):
    """Repository for User collection operations."""
    
    def __init__(self):
        super().__init__("users", User)
    
    def create_user(self, email: str, password: str) -> Optional[User]:
        """
        Create new user with hashed password.
        
        Args:
            email: User email
            password: Plain text password (will be hashed)
        
        Returns:
            Created User instance or None on failure
        """
        try:
            # Check if user already exists
            if self.find_by_email(email):
                logger.warning(f"User already exists: {email}")
                raise ValueError(f"User with email {email} already exists")
            
            # Create password hash
            password_hash = User.create_password_hash(password)
            
            # Create user model
            user = User(
                email=email,
                password_hash=password_hash,
                is_active=True
            )
            
            # Insert to database
            user_id = self.create(user)
            
            if user_id:
                user.id = user_id
                logger.info(f"✓ Created user: {email} (ID: {user_id})")
                return user
            
            return None
            
        except ValueError as e:
            raise e
        except Exception as e:
            logger.error(f"Error creating user: {e}", exc_info=True)
            raise RuntimeError(f"User creation failed: {e}")
    
    def find_by_email(self, email: str) -> Optional[User]:
        """
        Find user by email address.
        
        Args:
            email: User email
        
        Returns:
            User instance or None if not found
        """
        return self.find_one({"email": email.lower().strip()})
    
    def authenticate(self, email: str, password: str) -> Optional[User]:
        """
        Authenticate user with email and password.
        
        Args:
            email: User email
            password: Plain text password
        
        Returns:
            User instance if authenticated, None otherwise
        """
        user = self.find_by_email(email)
        
        if not user:
            logger.warning(f"Authentication failed: User not found - {email}")
            return None
        
        if not user.is_active:
            logger.warning(f"Authentication failed: User inactive - {email}")
            return None
        
        if not user.verify_password(password):
            logger.warning(f"Authentication failed: Invalid password - {email}")
            return None
        
        logger.info(f"✓ User authenticated: {email}")
        return user
    
    def activate_user(self, user_id: str) -> bool:
        """
        Activate user account.
        
        Args:
            user_id: User ID
        
        Returns:
            True if activated, False otherwise
        """
        return self.update_by_id(user_id, {"is_active": True})
    
    def deactivate_user(self, user_id: str) -> bool:
        """
        Deactivate user account.
        
        Args:
            user_id: User ID
        
        Returns:
            True if deactivated, False otherwise
        """
        return self.update_by_id(user_id, {"is_active": False})
    
    def update_password(self, user_id: str, new_password: str) -> bool:
        """
        Update user password.

        Args:
            user_id: User ID
            new_password: New plain text password (will be hashed)

        Returns:
            True if updated, False otherwise
        """
        try:
            password_hash = User.create_password_hash(new_password)
            result = self.update_by_id(user_id, {"password_hash": password_hash})

            if result:
                logger.info(f"✓ Password updated for user: {user_id}")

            return result

        except Exception as e:
            logger.error(f"Error updating password: {e}", exc_info=True)
            return False

    def increment_fsr_count(self, user_id: str, count: int = 1) -> bool:
        """
        Increment FSR generated count for a user.

        Args:
            user_id: User ID
            count: Number to increment by (default: 1)

        Returns:
            True if updated, False otherwise
        """
        try:
            from bson import ObjectId
            if not ObjectId.is_valid(user_id):
                logger.error(f"Invalid user_id: {user_id}")
                return False

            # Use MongoDB $inc operator to atomically increment
            result = self.collection.update_one(
                {"_id": ObjectId(user_id)},
                {"$inc": {"fsr_generated_count": count}}
            )

            if result.modified_count > 0:
                logger.info(f"✓ Incremented FSR count for user {user_id} by {count}")
                return True

            logger.warning(f"No user found to increment FSR count: {user_id}")
            return False

        except Exception as e:
            logger.error(f"Error incrementing FSR count: {e}", exc_info=True)
            return False

    def get_fsr_count(self, user_id: str) -> int:
        """
        Get FSR generated count for a user.

        Args:
            user_id: User ID

        Returns:
            FSR count or 0 if user not found
        """
        try:
            user = self.find_by_id(user_id)
            return user.fsr_generated_count if user else 0
        except Exception as e:
            logger.error(f"Error getting FSR count: {e}", exc_info=True)
            return 0
    
    def get_all_active_users(self, skip: int = 0, limit: int = 100) -> List[User]:
        """
        Get all active users.
        
        Args:
            skip: Number of users to skip
            limit: Maximum number of users to return
        
        Returns:
            List of active users
        """
        return self.find_many({"is_active": True}, skip=skip, limit=limit, sort_by="created_at")
    
    def count_active_users(self) -> int:
        """
        Count active users.
        
        Returns:
            Number of active users
        """
        return self.count({"is_active": True})
