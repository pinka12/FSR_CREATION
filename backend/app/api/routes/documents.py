from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from typing import List, Optional
from app.services.document_service import upload_and_process_documents
from app.services.job_service import create_job
from app.api.deps import get_current_user_id, rate_limit_user
from fastapi import Depends
from app.services.job_executor import submit_job
from app.tasks import process_documents_task, process_documents_urls_task

router = APIRouter()


@router.post("/upload")
async def upload_documents(
    user_id: str = Form(...),
    category: str = Form(...),
    claim_id: Optional[str] = Form(None),
    files: List[UploadFile] = File(...),
    async_mode: bool = Form(False),
    use_queue: bool = Form(True),
    current_user_id: str = Depends(get_current_user_id),
    _: bool = Depends(rate_limit_user)
):
    try:
        if user_id != current_user_id:
            raise HTTPException(status_code=403, detail="FORBIDDEN")

        if async_mode:
            from app.services.document_service import _save_uploads_to_temp
            file_paths = _save_uploads_to_temp(files)
            job_id = create_job("document_processing", {
                "user_id": user_id,
                "category": category,
                "claim_id": claim_id,
                "file_paths": file_paths
            })
            if use_queue:
                process_documents_task.delay(job_id, user_id, category, claim_id, file_paths)
            else:
                submit_job(lambda: process_documents_task(job_id, user_id, category, claim_id, file_paths))
            return {"job_id": job_id, "status": "queued"}

        return await upload_and_process_documents(
            user_id=user_id,
            category=category,
            claim_id=claim_id,
            files=files
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/ingest")
async def ingest_documents(
    payload: dict,
    current_user_id: str = Depends(get_current_user_id),
    _: bool = Depends(rate_limit_user)
):
    try:
        user_id = payload.get("user_id")
        category = payload.get("category")
        claim_id = payload.get("claim_id")
        files = payload.get("files", [])
        if user_id != current_user_id:
            raise HTTPException(status_code=403, detail="FORBIDDEN")

        job_id = create_job("document_processing_urls", {
            "user_id": user_id,
            "category": category,
            "claim_id": claim_id,
            "files": files
        })
        process_documents_urls_task.delay(job_id, user_id, category, claim_id, files)
        return {"job_id": job_id, "status": "queued"}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))