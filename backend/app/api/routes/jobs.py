from fastapi import APIRouter, HTTPException
from app.services.job_service import get_job, list_jobs
from app.api.deps import get_current_user_id, rate_limit_user
from fastapi import Depends

router = APIRouter()


@router.get("/{job_id}")
def read_job(job_id: str, current_user_id: str = Depends(get_current_user_id), _: bool = Depends(rate_limit_user)):
    try:
        job = get_job(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="JOB_NOT_FOUND")
        if job.get("user_id") and job.get("user_id") != current_user_id:
            raise HTTPException(status_code=403, detail="FORBIDDEN")
        return job
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("")
def list_user_jobs(user_id: str, current_user_id: str = Depends(get_current_user_id), _: bool = Depends(rate_limit_user)):
    try:
        if user_id != current_user_id:
            raise HTTPException(status_code=403, detail="FORBIDDEN")
        return list_jobs(user_id=user_id, limit=50)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))