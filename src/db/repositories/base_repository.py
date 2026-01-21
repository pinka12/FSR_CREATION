"""
Base repository pattern for MongoDB operations.
Provides common CRUD operations for all collections.
"""

import logging
from typing import Optional, List, Dict, Any, Type, TypeVar
from datetime import datetime
from bson import ObjectId
from pymongo.collection import Collection
from pymongo.errors import DuplicateKeyError, PyMongoError
from ..models.base import BaseDBModel
from ..connection import get_database

logger = logging.getLogger("insurance_claim_processor")

T = TypeVar('T', bound=BaseDBModel)


class BaseRepository:
    """
    Base repository with common CRUD operations.
    
    Implements repository pattern for MongoDB collections.
    All specific repositories should inherit from this class.
    """
    
    def __init__(self, collection_name: str, model_class: Type[T]):
        """
        Initialize repository.
        
        Args:
            collection_name: Name of MongoDB collection
            model_class: Pydantic model class for this collection
        """
        self.collection_name = collection_name
        self.model_class = model_class
        self._collection: Optional[Collection] = None
    
    @property
    def collection(self) -> Collection:
        """Get MongoDB collection (lazy loading)."""
        if self._collection is None:
            db = get_database()
            self._collection = db[self.collection_name]
        return self._collection
    
    def create(self, model: T) -> Optional[str]:
        """
        Insert new document.
        
        Args:
            model: Model instance to insert
        
        Returns:
            Inserted document ID as string, or None on failure
        """
        try:
            doc_dict = model.to_mongo_dict()
            result = self.collection.insert_one(doc_dict)
            
            logger.info(f"✓ Created {self.collection_name} document: {result.inserted_id}")
            return str(result.inserted_id)
            
        except DuplicateKeyError as e:
            logger.error(f"Duplicate key error in {self.collection_name}: {e}")
            raise ValueError(f"Document with this key already exists")
        except PyMongoError as e:
            logger.error(f"Error creating {self.collection_name}: {e}", exc_info=True)
            return None
    
    def find_by_id(self, doc_id: str) -> Optional[T]:
        """
        Find document by ID.
        
        Args:
            doc_id: Document ID as string
        
        Returns:
            Model instance or None if not found
        """
        try:
            if not ObjectId.is_valid(doc_id):
                logger.warning(f"Invalid ObjectId: {doc_id}")
                return None
            
            doc = self.collection.find_one({"_id": ObjectId(doc_id), "is_deleted": False})
            
            if doc:
                return self.model_class.from_mongo(doc)
            return None
            
        except PyMongoError as e:
            logger.error(f"Error finding {self.collection_name} by ID: {e}", exc_info=True)
            return None
    
    def find_one(self, query: Dict[str, Any], include_deleted: bool = False) -> Optional[T]:
        """
        Find one document by query.
        
        Args:
            query: MongoDB query dict
            include_deleted: Include soft-deleted documents
        
        Returns:
            Model instance or None if not found
        """
        try:
            if not include_deleted:
                query["is_deleted"] = False
            
            doc = self.collection.find_one(query)
            
            if doc:
                return self.model_class.from_mongo(doc)
            return None
            
        except PyMongoError as e:
            logger.error(f"Error finding {self.collection_name}: {e}", exc_info=True)
            return None
    
    def find_many(
        self, 
        query: Dict[str, Any], 
        skip: int = 0, 
        limit: int = 100,
        sort_by: Optional[str] = None,
        sort_order: int = -1,
        include_deleted: bool = False
    ) -> List[T]:
        """
        Find multiple documents.
        
        Args:
            query: MongoDB query dict
            skip: Number of documents to skip
            limit: Maximum number of documents to return
            sort_by: Field name to sort by
            sort_order: 1 for ascending, -1 for descending
            include_deleted: Include soft-deleted documents
        
        Returns:
            List of model instances
        """
        try:
            if not include_deleted:
                query["is_deleted"] = False
            
            cursor = self.collection.find(query).skip(skip).limit(limit)
            
            if sort_by:
                cursor = cursor.sort(sort_by, sort_order)
            
            return [self.model_class.from_mongo(doc) for doc in cursor]
            
        except PyMongoError as e:
            logger.error(f"Error finding many {self.collection_name}: {e}", exc_info=True)
            return []
    
    def update_by_id(self, doc_id: str, update_data: Dict[str, Any]) -> bool:
        """
        Update document by ID.
        
        Args:
            doc_id: Document ID as string
            update_data: Fields to update
        
        Returns:
            True if updated, False otherwise
        """
        try:
            if not ObjectId.is_valid(doc_id):
                logger.warning(f"Invalid ObjectId: {doc_id}")
                return False
            
            # Always update the updated_at timestamp
            update_data["updated_at"] = datetime.utcnow()
            
            result = self.collection.update_one(
                {"_id": ObjectId(doc_id), "is_deleted": False},
                {"$set": update_data}
            )
            
            if result.modified_count > 0:
                logger.info(f"✓ Updated {self.collection_name}: {doc_id}")
                return True
            
            logger.warning(f"No {self.collection_name} found to update: {doc_id}")
            return False
            
        except PyMongoError as e:
            logger.error(f"Error updating {self.collection_name}: {e}", exc_info=True)
            return False
    
    def soft_delete_by_id(self, doc_id: str) -> bool:
        """
        Soft delete document by ID.
        
        Args:
            doc_id: Document ID as string
        
        Returns:
            True if deleted, False otherwise
        """
        return self.update_by_id(doc_id, {"is_deleted": True})
    
    def hard_delete_by_id(self, doc_id: str) -> bool:
        """
        Permanently delete document by ID.
        
        Args:
            doc_id: Document ID as string
        
        Returns:
            True if deleted, False otherwise
        """
        try:
            if not ObjectId.is_valid(doc_id):
                logger.warning(f"Invalid ObjectId: {doc_id}")
                return False
            
            result = self.collection.delete_one({"_id": ObjectId(doc_id)})
            
            if result.deleted_count > 0:
                logger.info(f"✓ Hard deleted {self.collection_name}: {doc_id}")
                return True
            
            logger.warning(f"No {self.collection_name} found to delete: {doc_id}")
            return False
            
        except PyMongoError as e:
            logger.error(f"Error deleting {self.collection_name}: {e}", exc_info=True)
            return False
    
    def count(self, query: Dict[str, Any], include_deleted: bool = False) -> int:
        """
        Count documents matching query.
        
        Args:
            query: MongoDB query dict
            include_deleted: Include soft-deleted documents
        
        Returns:
            Document count
        """
        try:
            if not include_deleted:
                query["is_deleted"] = False
            
            return self.collection.count_documents(query)
            
        except PyMongoError as e:
            logger.error(f"Error counting {self.collection_name}: {e}", exc_info=True)
            return 0
    
    def exists(self, query: Dict[str, Any]) -> bool:
        """
        Check if document exists.
        
        Args:
            query: MongoDB query dict
        
        Returns:
            True if exists, False otherwise
        """
        return self.count(query) > 0
