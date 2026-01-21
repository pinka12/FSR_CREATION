"""
Database initialization script.
Run this to create indexes and verify MongoDB connection.
"""

import sys
import logging
from dotenv import load_dotenv

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def initialize_database():
    """Initialize MongoDB database with indexes."""
    try:
        # Load environment variables
        load_dotenv()
        
        logger.info("="*80)
        logger.info("MongoDB Database Initialization")
        logger.info("="*80)
        
        # Import database components
        from src.db.connection import MongoDBConnection, check_connection
        from src.db.config import DatabaseConfig
        
        # Check connection
        logger.info(f"Connecting to: {DatabaseConfig.MONGODB_DATABASE}")
        
        if not check_connection():
            logger.error("✗ Failed to connect to MongoDB")
            logger.info("\nPlease check:")
            logger.info("  1. MongoDB is running")
            logger.info("  2. MONGODB_URI is correct in .env file")
            logger.info("  3. Network/firewall settings")
            return False
        
        logger.info("✓ MongoDB connection successful")
        
        # Get database instance (this triggers index creation)
        db_conn = MongoDBConnection.get_instance()
        db = db_conn.database
        
        # List collections
        collections = db.list_collection_names()
        logger.info(f"\nCollections: {collections if collections else 'None (will be created on first use)'}")
        
        # Show indexes for each collection
        logger.info("\nIndexes created:")
        for collection_name in ['users', 'usage', 'documents', 'generated_excels']:
            indexes = list(db[collection_name].list_indexes())
            logger.info(f"\n  {collection_name}:")
            for idx in indexes:
                logger.info(f"    - {idx['name']}: {idx.get('key', {})}")
        
        logger.info("\n" + "="*80)
        logger.info("✓ Database initialized successfully!")
        logger.info("="*80)
        
        logger.info("\nNext steps:")
        logger.info("  1. Collections will be created automatically when you insert data")
        logger.info("  2. Run your application normally")
        logger.info("  3. Use repositories to interact with the database")
        
        return True
        
    except ImportError as e:
        logger.error(f"✗ Import error: {e}")
        logger.info("\nMake sure you've installed dependencies:")
        logger.info("  pip install -r requirements.txt")
        return False
    except Exception as e:
        logger.error(f"✗ Error: {e}", exc_info=True)
        return False


if __name__ == "__main__":
    success = initialize_database()
    sys.exit(0 if success else 1)
