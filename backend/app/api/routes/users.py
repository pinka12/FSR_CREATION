from fastapi import APIRouter, HTTPException
from app.db.models import CreditState, FSRHistoryItem, UserProfileUpdate
from app.api.deps import get_current_user_id
from fastapi import Depends
from app.services.users_service import (
    get_user_credits,
    update_user_profile,
    get_fsr_history
)

router = APIRouter()


@router.get("/{user_id}/credits", response_model=CreditState)
def credits(user_id: str, current_user_id: str = Depends(get_current_user_id)):
    try:
        return get_user_credits(user_id)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.put("/{user_id}/profile")
def update_profile(user_id: str, payload: UserProfileUpdate, current_user_id: str = Depends(get_current_user_id)):
    try:
        return update_user_profile(user_id, payload)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/{user_id}/fsr-history", response_model=list[FSRHistoryItem])
def fsr_history(user_id: str, current_user_id: str = Depends(get_current_user_id)):
    try:
        return get_fsr_history(user_id)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
