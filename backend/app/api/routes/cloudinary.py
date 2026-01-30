from fastapi import APIRouter, HTTPException
from time import time
from app.services.cloudinary_direct import get_upload_signature
from app.api.deps import get_current_user_id, rate_limit_user
from fastapi import Depends

router = APIRouter()


@router.get("/signature")
def signature(current_user_id: str = Depends(get_current_user_id), _: bool = Depends(rate_limit_user)):
    try:
        ts = int(time())
        return get_upload_signature({"timestamp": ts, "folder": "insurance_claims/direct"})
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))