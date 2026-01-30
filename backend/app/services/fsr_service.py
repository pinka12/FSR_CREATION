import os
import tempfile
from typing import Optional
from anyio import to_thread

from app.db.models import FSRGenerateRequest, FSRGenerateResponse
from app.db.mongo import get_collection

# Reuse existing Excel generation logic exactly as-is
from src.ui.services.excel_export_service import ExcelExportService
from src.db.repositories.document_repository import DocumentRepository
from src.db.repositories.user_repository import UserRepository
from src.excel.excel_populator import generate_output_filename
from app.db.mongo import get_collection
from app.services.users_service import extract_metadata_from_docs


class NoCreditsError(Exception):
    pass


def _get_remaining_credits(user_id: str) -> int:
    col = get_collection("user_credits")
    doc = col.find_one({"user_id": user_id})
    return int(doc.get("remaining", 0)) if doc else 0


def _decrement_credit(user_id: str) -> None:
    col = get_collection("user_credits")
    col.update_one({"user_id": user_id}, {"$inc": {"remaining": -1}}, upsert=True)


def _generate_sync(request: FSRGenerateRequest) -> FSRGenerateResponse:
    if _get_remaining_credits(request.user_id) <= 0:
        raise NoCreditsError()

    output_filename = request.output_filename or generate_output_filename(
        claim_id=request.claim_id,
        user_id=request.user_id
    )

    output_path = os.path.join(tempfile.gettempdir(), output_filename)

    export_service = ExcelExportService()
    document_repo = DocumentRepository()
    user_repo = UserRepository()

    record_count, excel_cloud_data = export_service.export_to_excel(
        user_id=request.user_id,
        output_path=output_path,
        document_repo=document_repo,
        user_repo=user_repo,
        claim_id=request.claim_id
    )

    if request.claim_id:
        docs = document_repo.find_by_claim_id(request.claim_id)
        meta = extract_metadata_from_docs(docs)
        get_collection("fsr_metadata").update_one(
            {"user_id": request.user_id, "claim_id": request.claim_id},
            {"$set": {
                "policy_no": meta.get("policy_no"),
                "claim_no": meta.get("claim_no") or request.claim_id,
                "vehicle_no": meta.get("vehicle_no"),
                "status": "Ready",
                "excel_id": excel_cloud_data.get("excel_id") if excel_cloud_data else None
            }},
            upsert=True
        )

    _decrement_credit(request.user_id)

    return FSRGenerateResponse(
        record_count=record_count,
        excel_id=excel_cloud_data.get("excel_id") if excel_cloud_data else None,
        excel_blob_url=excel_cloud_data.get("blob_url") if excel_cloud_data else None,
        claim_id=excel_cloud_data.get("claim_id") if excel_cloud_data else request.claim_id,
        gst_summary=excel_cloud_data.get("gst_summary") if excel_cloud_data else None
    )


async def generate_fsr_excel(request: FSRGenerateRequest) -> FSRGenerateResponse:
    return await to_thread.run_sync(_generate_sync, request)
