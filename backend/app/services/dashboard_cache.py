import hashlib
from functools import lru_cache
from os import getenv

from pydantic import ValidationError
from redis import Redis
from redis.exceptions import RedisError

from app.schemas.dashboard import DashboardStats


@lru_cache(maxsize=1)
def cache_client() -> Redis | None:
    url = getenv("REDIS_URL")
    return Redis.from_url(url, socket_timeout=0.5, socket_connect_timeout=0.5) if url else None


def cache_key(user_id: int, project_ids: list[int], version: int) -> str:
    scope = hashlib.sha256(",".join(map(str, project_ids)).encode()).hexdigest()
    return f"arth:dashboard:v1:{user_id}:{scope}:{version}"


def read_cache(client: Redis, key: str) -> DashboardStats | None:
    try:
        value = client.get(key)
        return DashboardStats.model_validate_json(value) if value else None
    except (RedisError, ValidationError):
        return None


def store_cache(client: Redis, key: str, stats: DashboardStats) -> None:
    try:
        client.set(key, stats.model_dump_json(), ex=15)
    except RedisError:
        pass
