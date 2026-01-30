from app.services.bundle_service import generate_fsr_bundle
from app.services.job_service import create_job, update_job


def run_bundle_job(job_id: str, user_id: str, claim_id: str):
    try:
        update_job(job_id, "in_progress")
        result = generate_fsr_bundle(user_id=user_id, claim_id=claim_id)
        update_job(job_id, "succeeded", result=result)
    except Exception as exc:
        update_job(job_id, "failed", error=str(exc))