from fastapi import APIRouter, HTTPException
from app.db.models import FSRGenerateRequest, FSRGenerateResponse
from app.services.fsr_service import generate_fsr_excel, NoCreditsError
from app.services.bundle_service import generate_fsr_bundle
from app.api.deps import get_current_user_id, rate_limit_user
from fastapi import Depends
from app.services.job_service import create_job
from app.tasks import generate_bundle_task

router = APIRouter()


@router.post("/generate", response_model=FSRGenerateResponse)
async def generate_fsr(request: FSRGenerateRequest, current_user_id: str = Depends(get_current_user_id), _: bool = Depends(rate_limit_user)):
    try:
        if request.user_id != current_user_id:
            raise HTTPException(status_code=403, detail="FORBIDDEN")
        return await generate_fsr_excel(request)
    except NoCreditsError:
        raise HTTPException(status_code=402, detail="NO_CREDITS")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/bundle")
def generate_bundle(user_id: str, claim_id: str, async_mode: bool = False, current_user_id: str = Depends(get_current_user_id), _: bool = Depends(rate_limit_user)):
    try:
        if user_id != current_user_id:
            raise HTTPException(status_code=403, detail="FORBIDDEN")

        if async_mode:
            job_id = create_job("bundle_generation", {"user_id": user_id, "claim_id": claim_id})
            generate_bundle_task.delay(job_id, user_id, claim_id)
            return {"job_id": job_id, "status": "queued"}

        return generate_fsr_bundle(user_id=user_id, claim_id=claim_id)
    except NoCreditsError:
        raise HTTPException(status_code=402, detail="NO_CREDITS")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))