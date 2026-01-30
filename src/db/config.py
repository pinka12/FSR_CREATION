"""
Database and Cloudinary configuration.
Load settings from environment variables.
"""

import os
import sys
from typing import Optional
from dotenv import load_dotenv

# Handle PyInstaller bundled app
def get_base_path():
    """Get the base path for the application (works with PyInstaller)."""
    if getattr(sys, 'frozen', False):
        # Running as compiled executable
        return sys._MEIPASS
    else:
        # Running as script
        return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Load .env from the correct location
env_path = os.path.join(get_base_path(), '.env')
load_dotenv(dotenv_path=env_path)


class DatabaseConfig:
    """MongoDB database configuration."""
    
    # MongoDB settings
    MONGODB_URI: str = os.getenv("MONGODB_URI", "mongodb://localhost:27017/")
    MONGODB_DATABASE: str = os.getenv("MONGODB_DATABASE", "insurance_claims")
    MONGODB_MAX_POOL_SIZE: int = int(os.getenv("MONGODB_MAX_POOL_SIZE", "10"))
    MONGODB_MIN_POOL_SIZE: int = int(os.getenv("MONGODB_MIN_POOL_SIZE", "1"))
    
    # Connection timeout settings
    MONGODB_SERVER_SELECTION_TIMEOUT_MS: int = int(os.getenv("MONGODB_SERVER_SELECTION_TIMEOUT_MS", "5000"))
    MONGODB_CONNECT_TIMEOUT_MS: int = int(os.getenv("MONGODB_CONNECT_TIMEOUT_MS", "10000"))
    
    @classmethod
    def get_connection_string(cls) -> str:
        """Get MongoDB connection string."""
        return cls.MONGODB_URI
    
    @classmethod
    def validate(cls) -> bool:
        """Validate configuration."""
        if not cls.MONGODB_URI:
            raise ValueError("MONGODB_URI is not set in environment variables")
        if not cls.MONGODB_DATABASE:
            raise ValueError("MONGODB_DATABASE is not set in environment variables")
        return True


class CloudinaryConfig:
    """Cloudinary storage configuration."""
    
    CLOUDINARY_CLOUD_NAME: str = os.getenv("CLOUDINARY_CLOUD_NAME", "")
    CLOUDINARY_API_KEY: str = os.getenv("CLOUDINARY_API_KEY", "")
    CLOUDINARY_API_SECRET: str = os.getenv("CLOUDINARY_API_SECRET", "")
    
    # Upload settings
    CLOUDINARY_MAX_FILE_SIZE: int = int(os.getenv("CLOUDINARY_MAX_FILE_SIZE", str(10 * 1024 * 1024)))  # 10MB default
    CLOUDINARY_ALLOWED_FORMATS: list = ["pdf", "png", "jpg", "jpeg", "xlsx", "xls"]
    
    # Folder structure
    CLOUDINARY_DOCUMENTS_FOLDER: str = "insurance_claims/documents"
    CLOUDINARY_EXCELS_FOLDER: str = "insurance_claims/excels"
    
    @classmethod
    def validate(cls) -> bool:
        """Validate Cloudinary configuration."""
        if not cls.CLOUDINARY_CLOUD_NAME:
            raise ValueError("CLOUDINARY_CLOUD_NAME is not set in environment variables")
        if not cls.CLOUDINARY_API_KEY:
            raise ValueError("CLOUDINARY_API_KEY is not set in environment variables")
        if not cls.CLOUDINARY_API_SECRET:
            raise ValueError("CLOUDINARY_API_SECRET is not set in environment variables")
        return True
    
    @classmethod
    def is_configured(cls) -> bool:
        """Check if Cloudinary is configured (without raising errors)."""
        return bool(cls.CLOUDINARY_CLOUD_NAME and cls.CLOUDINARY_API_KEY and cls.CLOUDINARY_API_SECRET)


class SecurityConfig:
    """Security and authentication configuration."""
    
    SECRET_KEY: str = os.getenv("SECRET_KEY", "change-me-in-production")
    PASSWORD_SALT_ROUNDS: int = int(os.getenv("PASSWORD_SALT_ROUNDS", "12"))
    
    # Usage limits
    DEFAULT_REQUEST_LIMIT: int = int(os.getenv("DEFAULT_REQUEST_LIMIT", "100"))
    USAGE_RESET_INTERVAL_HOURS: int = int(os.getenv("USAGE_RESET_INTERVAL_HOURS", "24"))
    
    @classmethod
    def validate(cls) -> bool:
        """Validate security configuration."""
        if cls.SECRET_KEY == "change-me-in-production":
            import warnings
            warnings.warn("SECRET_KEY is using default value. Please set a secure key in production.")
        return True


# Validate configurations on import
try:
    DatabaseConfig.validate()
    SecurityConfig.validate()
except Exception as e:
    import warnings
    warnings.warn(f"Configuration validation warning: {e}")
