from datetime import datetime
from typing import Any, Dict, Optional
from bson import ObjectId

from app.db.mongo import get_collection


def create_job(job_type: str, payload: Dict[str, Any]) -> str:
    col = get_collection("jobs")
    doc = {
        "job_type": job_type,
        "payload": payload,
        "user_id": payload.get("user_id"),
        "status": "queued",
        "error": None,
        "result": None,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow()
    }
    res = col.insert_one(doc)
    return str(res.inserted_id)


def update_job(job_id: str, status: str, result: Optional[Dict[str, Any]] = None, error: Optional[str] = None) -> None:
    col = get_collection("jobs")
    col.update_one(
        {"_id": ObjectId(job_id)},
        {"$set": {"status": status, "result": result, "error": error, "updated_at": datetime.utcnow()}}
    )


def get_job(job_id: str) -> Optional[Dict[str, Any]]:
    col = get_collection("jobs")
    doc = col.find_one({"_id": ObjectId(job_id)})
    if not doc:
        return None
    doc["id"] = str(doc.pop("_id"))
    return doc


def list_jobs(user_id: Optional[str] = None, limit: int = 50) -> list[Dict[str, Any]]:
    col = get_collection("jobs")
    query = {}
    if user_id:
        query["user_id"] = user_id
    cursor = col.find(query).sort("created_at", -1).limit(limit)
    results = []
    for doc in cursor:
        doc["id"] = str(doc.pop("_id"))
        results.append(doc)
    return results


def dead_letter_job(job_id: str, payload: Dict[str, Any], error: str) -> None:
    col = get_collection("dead_letter_jobs")
    col.insert_one({
        "job_id": job_id,
        "payload": payload,
        "error": error,
        "created_at": datetime.utcnow()
    })