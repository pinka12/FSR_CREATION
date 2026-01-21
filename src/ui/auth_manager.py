"""
Simple authentication manager for user login.
"""

import logging
from typing import Optional
from src.db.repositories.user_repository import UserRepository
from src.db.models.user import User

logger = logging.getLogger("insurance_claim_processor")


class AuthManager:
    """
    Simple authentication manager.
    Validates user credentials and returns user_id.
    """
    
    def __init__(self, user_repo: UserRepository):
        """
        Initialize auth manager.
        
        Args:
            user_repo: UserRepository instance for database access
        """
        self.user_repo = user_repo
    
    def authenticate(self, email: str, password: str) -> Optional[str]:
        """
        Authenticate user with email and password.
        
        Args:
            email: User email address
            password: Plain text password
        
        Returns:
            User ID (as string) if authentication successful, None otherwise
        """
        try:
            # Validate inputs
            if not email or not password:
                logger.warning("Authentication failed: Empty email or password")
                return None
            
            # Find user by email
            user = self.user_repo.find_by_email(email)
            
            if not user:
                logger.warning(f"Authentication failed: User not found - {email}")
                return None
            
            # Check if account is active
            if not user.is_active:
                logger.warning(f"Authentication failed: Account inactive - {email}")
                return None
            
            # Verify password
            if not user.verify_password(password):
                logger.warning(f"Authentication failed: Invalid password - {email}")
                return None
            
            # Success
            logger.info(f"✓ User authenticated successfully: {email} (ID: {user.id})")
            return str(user.id)
        
        except Exception as e:
            logger.error(f"Authentication error: {str(e)}", exc_info=True)
            return None
    
    def get_user_by_id(self, user_id: str) -> Optional[User]:
        """
        Get user by ID.
        
        Args:
            user_id: User ID
        
        Returns:
            User instance or None
        """
        try:
            return self.user_repo.find_by_id(user_id)
        except Exception as e:
            logger.error(f"Error fetching user: {str(e)}", exc_info=True)
            return None
