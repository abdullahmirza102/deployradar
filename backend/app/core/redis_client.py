import redis
import redis.asyncio as redis_async

from app.core.config import get_settings

settings = get_settings()

redis_client = redis.Redis.from_url(settings.redis_url, decode_responses=True)
redis_async_client = redis_async.from_url(settings.redis_url, decode_responses=True)
