from fastapi import HTTPException
import redis
from redis.exceptions import ConnectionError as RedisConnectionError
from app.core.config import settings

_rate_client = None


def get_redis_client():
    global _rate_client
    if _rate_client is None:
        _rate_client = redis.Redis.from_url(settings.redis_url)
    return _rate_client


def rate_limit(key: str, limit: int, window_seconds: int):
    r = get_redis_client()
    now_key = f"rl:{key}"
    pipe = r.pipeline()
    pipe.incr(now_key, 1)
    pipe.expire(now_key, window_seconds)
    try:
        current, _ = pipe.execute()
        if current > limit:
            raise HTTPException(status_code=429, detail="RATE_LIMIT")
    except RedisConnectionError:
        # If Redis is down, don't block requests in local/dev
        return
