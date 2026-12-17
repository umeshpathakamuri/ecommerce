import json
import logging
from typing import Any, Optional
from uuid import UUID
import redis.asyncio as aioredis
from app.core.config import settings

logger = logging.getLogger(__name__)

class RedisClient:
    def __init__(self):
        self._client: Optional[aioredis.Redis] = None
        self._available: bool = True

    async def get_client(self) -> Optional[aioredis.Redis]:
        if not self._available:
            return None
        if self._client is None:
            try:
                self._client = aioredis.from_url(
                    settings.REDIS_URL,
                    encoding="utf-8",
                    decode_responses=True,
                    socket_connect_timeout=1.5,
                )
                await self._client.ping()
            except Exception as e:
                logger.warning("Redis is not available, running in cache-bypass mode: %s", e)
                self._available = False
                self._client = None
                return None
        return self._client

    async def get(self, key: str) -> Optional[Any]:
        client = await self.get_client()
        if not client:
            return None
        try:
            val = await client.get(key)
            if val:
                return json.loads(val)
            return None
        except Exception:
            return None

    async def set(self, key: str, value: Any, expire_seconds: int = 300) -> bool:
        client = await self.get_client()
        if not client:
            return False
        try:
            serialized = json.dumps(value, default=str)
            await client.set(key, serialized, ex=expire_seconds)
            return True
        except Exception:
            return False

    async def delete(self, key: str) -> bool:
        client = await self.get_client()
        if not client:
            return False
        try:
            await client.delete(key)
            return True
        except Exception:
            return False

    async def delete_pattern(self, pattern: str) -> bool:
        client = await self.get_client()
        if not client:
            return False
        try:
            keys = await client.keys(pattern)
            if keys:
                await client.delete(*keys)
            return True
        except Exception:
            return False

redis_client = RedisClient()

# Backward compatibility functions for FastShip routes
_in_memory_blacklist = set()
_in_memory_verification_codes = {}

async def add_jti_to_blacklist(jti: str):
    _in_memory_blacklist.add(jti)
    client = await redis_client.get_client()
    if client:
        try:
            await client.set(f"blacklist:{jti}", "blacklisted", ex=86400)
        except Exception:
            pass

async def is_jti_blacklisted(jti: str) -> bool:
    if jti in _in_memory_blacklist:
        return True
    client = await redis_client.get_client()
    if client:
        try:
            return bool(await client.exists(f"blacklist:{jti}"))
        except Exception:
            pass
    return False

async def add_shipment_verification_code(id: UUID, code: int):
    _in_memory_verification_codes[str(id)] = str(code)
    client = await redis_client.get_client()
    if client:
        try:
            await client.set(f"otp:{id}", str(code), ex=3600)
        except Exception:
            pass

async def get_shipment_verification_code(id: UUID):
    client = await redis_client.get_client()
    if client:
        try:
            val = await client.get(f"otp:{id}")
            if val:
                return str(val)
        except Exception:
            pass
    return _in_memory_verification_codes.get(str(id))