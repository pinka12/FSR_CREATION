import os
import tempfile
import urllib.request
from typing import Dict, Any, List
from datetime import datetime

from app.db.mongo import get_collection
from app.services.fsr_service import NoCreditsError
from app.services.pdf_service import generate_pdf_from_images
from app.services.zip_service import create_zip

from src.db.repositories.document_repository import DocumentRepository
from src.db.repositories.user_repository import UserRepository
from src.db.services.cloudinary_service import CloudinaryService
from src.ui.services.excel_export_service import ExcelExportService
from src.excel.excel_populator import generate_output_filename


def _get_remaining_credits(user_id: str) -> int:
    col = get_collection("user_credits")
    doc = col.find_one({"user_id": user_id})
    return int(doc.get("remaining", 0)) if doc else 0


def _decrement_credit(user_id: str) -> None:
    col = get_collection("user_credits")
    col.update_one({"user_id": user_id}, {"$inc": {"remaining": -1}}, upsert=True)


def _download_documents(documents) -> List[Dict[str, Any]]:
    temp_dir = tempfile.mkdtemp(prefix="reportsaarthi_docs_")
    downloaded = []

    for doc in documents:
        url = doc.blob_url
        filename = doc.original_filename
        local_path = os.path.join(temp_dir, filename)

        try:
            urllib.request.urlretrieve(url, local_path)
            downloaded.append({
                "category": doc.document_category,
                "path": local_path,
                "filename": filename,
                "file_type": doc.file_type
            })
        except Exception:
            continue

    return downloaded


def _group_images_by_category(downloaded_docs: List[Dict[str, Any]]) -> Dict[str, List[str]]:
    grouped: Dict[str, List[str]] = {}
    for item in downloaded_docs:
        file_type = item.get("file_type", "").lower()
        path = item.get("path")
        if not path:
            continue
        if file_type in ["png", "jpg", "jpeg", "image/png", "image/jpeg", "image/jpg"]:
            grouped.setdefault(item.get("category", "OTHER"), []).append(path)
    return grouped


def generate_fsr_bundle(user_id: str, claim_id: str) -> Dict[str, Any]:
    if _get_remaining_credits(user_id) <= 0:
        raise NoCreditsError()

    doc_repo = DocumentRepository()
    user_repo = UserRepository()
    cloudinary = CloudinaryService()

    documents = doc_repo.find_by_claim_id(claim_id)
    downloaded_docs = _download_documents(documents)

    # Generate Excel via existing logic
    output_filename = generate_output_filename(claim_id=claim_id, user_id=user_id)
    excel_path = os.path.join(tempfile.gettempdir(), output_filename)

    export_service = ExcelExportService()
    record_count, excel_cloud_data = export_service.export_to_excel(
        user_id=user_id,
        output_path=excel_path,
        document_repo=doc_repo,
        user_repo=user_repo,
        claim_id=claim_id
    )

    # Generate PDF with 2x2 grid
    grouped_images = _group_images_by_category(downloaded_docs)
    pdf_path = os.path.join(tempfile.gettempdir(), f"{claim_id}_report.pdf")
    generate_pdf_from_images(grouped_images, pdf_path)

    # Build ZIP
    zip_path = os.path.join(tempfile.gettempdir(), f"{claim_id}_bundle.zip")
    items = [(excel_path, f"excel/{os.path.basename(excel_path)}"), (pdf_path, f"pdf/{os.path.basename(pdf_path)}")]
    for item in downloaded_docs:
        items.append((item["path"], f"documents/{item['filename']}"))
    create_zip(items, zip_path)

    zip_upload = cloudinary.upload_document(
        file_path=zip_path,
        original_filename=os.path.basename(zip_path),
        folder="insurance_claims/zips",
        generate_thumbnail=False
    )

    if zip_upload:
        col = get_collection("fsr_bundles")
        col.insert_one({
            "user_id": user_id,
            "claim_id": claim_id,
            "zip_cloudinary_id": zip_upload.get("cloudinary_id"),
            "zip_url": zip_upload.get("blob_url"),
            "excel_id": excel_cloud_data.get("excel_id") if excel_cloud_data else None,
            "created_at": datetime.utcnow()
        })

    _decrement_credit(user_id)

    return {
        "record_count": record_count,
        "excel": excel_cloud_data,
        "zip_url": zip_upload.get("blob_url") if zip_upload else None
    }