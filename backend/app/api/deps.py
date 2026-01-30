from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.security import verify_token
from app.core.limiter import rate_limit
from app.core.config import settings

security = HTTPBearer()


def get_current_user_id(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> str:
    token = credentials.credentials
    return verify_token(token)


def rate_limit_user(user_id: str = Depends(get_current_user_id)):
    rate_limit(user_id, settings.rate_limit_per_minute, 60)
    return True
