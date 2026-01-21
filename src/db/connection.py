"""
MongoDB connection manager using singleton pattern.
Provides a single connection pool shared across the application.
"""

import logging
from typing import Optional
from pymongo import MongoClient
from pymongo.database import Database
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
from .config import DatabaseConfig

logger = logging.getLogger("insurance_claim_processor")


class MongoDBConnection:
    """
    Singleton MongoDB connection manager.
    Ensures only one connection pool is created and shared across the application.
    """
    
    _instance: Optional['MongoDBConnection'] = None
    _client: Optional[MongoClient] = None
    _database: Optional[Database] = None
    
    def __new__(cls):
        """Singleton pattern implementation."""
        if cls._instance is None:
            cls._instance = super(MongoDBConnection, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        """Initialize connection (only once)."""
        if self._client is None:
            self._connect()
    
    def _connect(self):
        """Establish MongoDB connection."""
        try:
            logger.info("Connecting to MongoDB...")
            
            self._client = MongoClient(
                DatabaseConfig.get_connection_string(),
                maxPoolSize=DatabaseConfig.MONGODB_MAX_POOL_SIZE,
                minPoolSize=DatabaseConfig.MONGODB_MIN_POOL_SIZE,
                serverSelectionTimeoutMS=DatabaseConfig.MONGODB_SERVER_SELECTION_TIMEOUT_MS,
                connectTimeoutMS=DatabaseConfig.MONGODB_CONNECT_TIMEOUT_MS,
            )
            
            # Test connection
            self._client.admin.command('ping')
            
            self._database = self._client[DatabaseConfig.MONGODB_DATABASE]
            
            logger.info(f"✓ Connected to MongoDB: {DatabaseConfig.MONGODB_DATABASE}")
            
            # Create indexes on first connection
            self._create_indexes()
            
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            raise ConnectionError(f"Could not connect to MongoDB: {e}")
        except Exception as e:
            logger.error(f"Unexpected error connecting to MongoDB: {e}", exc_info=True)
            raise
    
    def _create_indexes(self):
        """Create database indexes for performance."""
        try:
            logger.info("Creating database indexes...")
            
            # Users collection indexes
            self._database.users.create_index("email", unique=True)
            self._database.users.create_index([("is_active", 1), ("is_deleted", 1)])
            
            # Usage collection indexes
            self._database.usage.create_index("user_id")
            self._database.usage.create_index("last_reset_at")
            
            # Documents collection indexes
            self._database.documents.create_index("user_id")
            self._database.documents.create_index("claim_id")
            self._database.documents.create_index([("user_id", 1), ("uploaded_at", -1)])
            self._database.documents.create_index("is_deleted")
            
            # Generated excels collection indexes
            self._database.generated_excels.create_index("user_id")
            self._database.generated_excels.create_index([("user_id", 1), ("generated_at", -1)])
            self._database.generated_excels.create_index("is_deleted")
            
            logger.info("✓ Database indexes created successfully")
            
        except Exception as e:
            logger.warning(f"Error creating indexes (may already exist): {e}")
    
    @property
    def client(self) -> MongoClient:
        """Get MongoDB client."""
        if self._client is None:
            self._connect()
        return self._client
    
    @property
    def database(self) -> Database:
        """Get database instance."""
        if self._database is None:
            self._connect()
        return self._database
    
    def close(self):
        """Close MongoDB connection."""
        if self._client is not None:
            logger.info("Closing MongoDB connection...")
            self._client.close()
            self._client = None
            self._database = None
            logger.info("✓ MongoDB connection closed")
    
    def is_connected(self) -> bool:
        """Check if connected to MongoDB."""
        try:
            if self._client is not None:
                self._client.admin.command('ping')
                return True
        except Exception:
            pass
        return False
    
    @classmethod
    def get_instance(cls) -> 'MongoDBConnection':
        """Get singleton instance."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance


# Convenience function to get database
def get_database() -> Database:
    """Get MongoDB database instance."""
    return MongoDBConnection.get_instance().database


# Convenience function to check connection
def check_connection() -> bool:
    """Check if MongoDB is connected."""
    return MongoDBConnection.get_instance().is_connected()
