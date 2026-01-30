from typing import Optional
from pymongo import MongoClient
from app.core.config import settings

_client: Optional[MongoClient] = None


def get_client() -> MongoClient:
    global _client
    if _client is None:
        _client = MongoClient(settings.mongo_uri)
    return _client


def get_db():
    return get_client()[settings.mongo_db]


def get_collection(name: str):
    return get_db()[name]