import os
import anyio
from celery import shared_task

from app.services.document_service import process_documents_from_paths, process_documents_from_urls
from app.services.bundle_service import generate_fsr_bundle
from app.services.job_service import update_job, dead_letter_job

MAX_RETRIES = int(os.getenv("CELERY_MAX_RETRIES", "3"))


@shared_task(name="tasks.process_documents", bind=True)
def process_documents_task(self, job_id: str, user_id: str, category: str, claim_id: str, file_paths: list):
    try:
        update_job(job_id, "in_progress")
        result = anyio.run(process_documents_from_paths, user_id, category, claim_id, file_paths)
        update_job(job_id, "succeeded", result=result)
    except Exception as exc:
        if self.request.retries < MAX_RETRIES:
            raise self.retry(exc=exc, countdown=2 ** self.request.retries)
        update_job(job_id, "failed", error=str(exc))
        dead_letter_job(job_id, {"user_id": user_id, "category": category, "claim_id": claim_id}, str(exc))


@shared_task(name="tasks.process_documents_urls", bind=True)
def process_documents_urls_task(self, job_id: str, user_id: str, category: str, claim_id: str, files: list):
    try:
        update_job(job_id, "in_progress")
        result = anyio.run(process_documents_from_urls, user_id, category, claim_id, files)
        update_job(job_id, "succeeded", result=result)
    except Exception as exc:
        if self.request.retries < MAX_RETRIES:
            raise self.retry(exc=exc, countdown=2 ** self.request.retries)
        update_job(job_id, "failed", error=str(exc))
        dead_letter_job(job_id, {"user_id": user_id, "category": category, "claim_id": claim_id}, str(exc))


@shared_task(name="tasks.generate_bundle", bind=True)
def generate_bundle_task(self, job_id: str, user_id: str, claim_id: str):
    try:
        update_job(job_id, "in_progress")
        result = generate_fsr_bundle(user_id=user_id, claim_id=claim_id)
        update_job(job_id, "succeeded", result=result)
    except Exception as exc:
        if self.request.retries < MAX_RETRIES:
            raise self.retry(exc=exc, countdown=2 ** self.request.retries)
        update_job(job_id, "failed", error=str(exc))
        dead_letter_job(job_id, {"user_id": user_id, "claim_id": claim_id}, str(exc))