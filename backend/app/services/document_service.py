import os
import tempfile
import urllib.request
from typing import List, Dict, Any, Optional
from fastapi import UploadFile

from src.agents.agent_invoker import extract_all_documents
from src.db.repositories.document_repository import DocumentRepository
from src.ui.services.document_persistence_service import DocumentPersistenceService
from app.core.config import settings


def _save_uploads_to_temp(files: List[UploadFile]) -> List[str]:
    temp_dir = tempfile.mkdtemp(prefix="reportsaarthi_uploads_")
    saved_paths: List[str] = []

    max_bytes = settings.max_upload_mb * 1024 * 1024

    for f in files:
        filename = f.filename or "upload"
        safe_name = filename.replace("/", "_").replace("\\", "_")
        path = os.path.join(temp_dir, safe_name)

        total = 0
        with open(path, "wb") as out:
            while True:
                chunk = f.file.read(1024 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > max_bytes:
                    raise ValueError(f"File too large (max {settings.max_upload_mb} MB)")
                out.write(chunk)

        saved_paths.append(path)

    return saved_paths


def _download_files_to_temp(files: List[Dict[str, Any]]) -> List[str]:
    temp_dir = tempfile.mkdtemp(prefix="reportsaarthi_remote_")
    saved_paths: List[str] = []

    for item in files:
        url = item.get("url")
        filename = item.get("filename") or "download"
        safe_name = filename.replace("/", "_").replace("\\", "_")
        path = os.path.join(temp_dir, safe_name)
        urllib.request.urlretrieve(url, path)
        saved_paths.append(path)

    return saved_paths


def _build_documents_payload(
    user_id: str,
    category: str,
    claim_id: Optional[str],
    file_paths: List[str]
) -> List[Dict[str, Any]]:
    filenames = [os.path.basename(p) for p in file_paths]

    return [
        {
            "file_path": file_paths if len(file_paths) > 1 else file_paths[0],
            "category": category,
            "document_id": f"doc_1_{category}",
            "filename": filenames if len(filenames) > 1 else filenames[0],
            "claim_id": claim_id,
            "user_id": user_id,
            "file_count": len(file_paths)
        }
    ]


async def process_documents_from_paths(
    user_id: str,
    category: str,
    claim_id: Optional[str],
    file_paths: List[str]
) -> Dict[str, Any]:
    documents = _build_documents_payload(user_id, category, claim_id, file_paths)

    # Extract with existing agent logic
    openai_api_key = os.getenv("OPENAI_API_KEY", "")
    results = await extract_all_documents(documents, openai_api_key)

    # Save documents + structured data using existing persistence service
    persistence_service = DocumentPersistenceService()
    document_repo = DocumentRepository()

    success_count, error_count, error_messages = persistence_service.save_documents_batch(
        documents=documents,
        results=results,
        user_id=user_id,
        document_repo=document_repo
    )

    return {
        "success": error_count == 0,
        "success_count": success_count,
        "error_count": error_count,
        "errors": error_messages
    }


async def process_documents_from_urls(
    user_id: str,
    category: str,
    claim_id: Optional[str],
    files: List[Dict[str, Any]]
) -> Dict[str, Any]:
    file_paths = _download_files_to_temp(files)
    return await process_documents_from_paths(user_id, category, claim_id, file_paths)


async def upload_and_process_documents(
    user_id: str,
    category: str,
    claim_id: Optional[str],
    files: List[UploadFile]
) -> Dict[str, Any]:
    file_paths = _save_uploads_to_temp(files)
    return await process_documents_from_paths(user_id, category, claim_id, file_paths)