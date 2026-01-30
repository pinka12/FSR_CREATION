from typing import Dict, Any
from pydantic import BaseModel

from app.db.mongo import get_collection
from app.core.security import create_access_token
from src.db.repositories.user_repository import UserRepository


class ForgotPasswordResponse(BaseModel):
    ok: bool = True


def _init_user_credits(user_id: str, credits: int) -> None:
    col = get_collection("user_credits")
    col.update_one({"user_id": user_id}, {"$set": {"remaining": credits}}, upsert=True)


def _get_user_credits(user_id: str) -> int:
    col = get_collection("user_credits")
    doc = col.find_one({"user_id": user_id})
    return int(doc.get("remaining", 0)) if doc else 0


def signup_user(email: str, password: str) -> Dict[str, Any]:
    user_repo = UserRepository()
    user = user_repo.create_user(email=email, password=password)
    if not user:
        raise ValueError("Failed to create user. Check MongoDB connection and configuration.")

    # Free plan default credits
    _init_user_credits(str(user.id), 2)

    token = create_access_token(str(user.id))
    return {
        "user": {
            "id": str(user.id),
            "email": user.email,
            "creditsRemaining": _get_user_credits(str(user.id))
        },
        "token": token
    }


def login_user(email: str, password: str) -> Dict[str, Any]:
    user_repo = UserRepository()
    user = user_repo.authenticate(email=email, password=password)
    if not user:
        raise ValueError("Invalid credentials")

    token = create_access_token(str(user.id))
    return {
        "user": {
            "id": str(user.id),
            "email": user.email,
            "creditsRemaining": _get_user_credits(str(user.id))
        },
        "token": token
    }
