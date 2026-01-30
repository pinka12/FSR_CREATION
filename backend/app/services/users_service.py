from typing import Dict, Any, List, Optional
from bson import ObjectId

from app.db.models import CreditState, FSRHistoryItem, UserProfileUpdate
from app.db.mongo import get_collection
from src.db.repositories.excel_repository import ExcelRepository
from src.db.repositories.document_repository import DocumentRepository


def get_user_credits(user_id: str) -> CreditState:
    col = get_collection("user_credits")
    doc = col.find_one({"user_id": user_id})
    remaining = int(doc.get("remaining", 0)) if doc else 0
    return CreditState(user_id=user_id, remaining=remaining)


def update_user_profile(user_id: str, payload: UserProfileUpdate) -> Dict[str, Any]:
    col = get_collection("user_profiles")
    update_data = {k: v for k, v in payload.model_dump().items() if v is not None}
    if not update_data:
        return {"ok": True}

    col.update_one({"user_id": user_id}, {"$set": update_data}, upsert=True)
    return {"ok": True}


def extract_metadata_from_docs(documents) -> Dict[str, Optional[str]]:
    policy_no = None
    claim_no = None
    vehicle_no = None

    for doc in documents:
        data = doc.structured_data or {}
        # Flatten possible containers
        for key in ["policy_details", "claim_summary", "rc_details", "invoice_details", "final_invoice_details"]:
            section = data.get(key, {}) if isinstance(data, dict) else {}
            if isinstance(section, dict):
                if not policy_no:
                    policy_no = section.get("policy_number") or section.get("policy_no")
                if not claim_no:
                    claim_no = section.get("claim_number") or section.get("claim_no") or section.get("claim_id")
                if not vehicle_no:
                    vehicle_no = section.get("vehicle_registration_number") or section.get("vehicle_no") or section.get("registration_no")

        # Also check top-level keys if present
        if isinstance(data, dict):
            if not policy_no:
                policy_no = data.get("policy_number") or data.get("policy_no")
            if not claim_no:
                claim_no = data.get("claim_number") or data.get("claim_no") or data.get("claim_id")
            if not vehicle_no:
                vehicle_no = data.get("vehicle_registration_number") or data.get("vehicle_no") or data.get("registration_no")

    return {
        "policy_no": policy_no,
        "claim_no": claim_no,
        "vehicle_no": vehicle_no
    }


def get_fsr_history(user_id: str) -> List[FSRHistoryItem]:
    excel_repo = ExcelRepository()
    doc_repo = DocumentRepository()
    meta_col = get_collection("fsr_metadata")

    reports = excel_repo.find_by_user_id(user_id, limit=50)
    items: List[FSRHistoryItem] = []

    for report in reports:
        claim_id = report.claim_id
        policy_no = None
        claim_no = None
        vehicle_no = None
        status = "Ready"

        if claim_id:
            meta_doc = meta_col.find_one({"user_id": user_id, "claim_id": claim_id})
            if meta_doc:
                policy_no = meta_doc.get("policy_no")
                claim_no = meta_doc.get("claim_no")
                vehicle_no = meta_doc.get("vehicle_no")
                status = meta_doc.get("status", status)

            docs = doc_repo.find_by_claim_id(claim_id)
            meta = extract_metadata_from_docs(docs)
            if not policy_no:
                policy_no = meta.get("policy_no")
            if not claim_no:
                claim_no = meta.get("claim_no")
            if not vehicle_no:
                vehicle_no = meta.get("vehicle_no")

        items.append(
            FSRHistoryItem(
                fsr_id=str(report.id),
                policy_no=policy_no,
                claim_no=claim_no or report.claim_id,
                vehicle_no=vehicle_no,
                status=status,
                excel_blob_url=report.excel_blob_url
            )
        )

    return items
