import redis
import json
import logging
from typing import Any, Optional
from app.config import settings

logger = logging.getLogger(__name__)

class RedisCache:
    """
    Enterprise Redis caching wrapper. Falls back gracefully without raising exceptions
    if the Redis server is unavailable.
    """
    def __init__(self, redis_url: str):
        try:
            self.client = redis.Redis.from_url(
                redis_url, 
                decode_responses=True, 
                socket_connect_timeout=2
            )
            # Send ping to verify active connection
            self.client.ping()
            self.enabled = True
            logger.info("Successfully established connection to Redis Cache server.")
        except Exception as e:
            logger.warning(f"Failed to connect to Redis server: {str(e)}. Cache operations will be bypassed.")
            self.client = None
            self.enabled = False

    def get(self, key: str) -> Optional[Any]:
        """
        Retrieves cached data, returning None on failure or cache miss.
        """
        if not self.enabled or not self.client:
            return None
        try:
            data = self.client.get(key)
            if data:
                return json.loads(data)
        except Exception as e:
            logger.error(f"Redis get transaction failed: {str(e)}")
        return None

    def set(self, key: str, value: Any, ttl_seconds: int = 30) -> None:
        """
        Saves data in cache with a TTL (default 30 seconds).
        """
        if not self.enabled or not self.client:
            return
        try:
            self.client.set(key, json.dumps(value), ex=ttl_seconds)
        except Exception as e:
            logger.error(f"Redis set transaction failed: {str(e)}")

cache_service = RedisCache(settings.REDIS_URL)
