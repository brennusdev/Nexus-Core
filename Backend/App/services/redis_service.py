import redis
from redis.exceptions import RedisError


def redis_client(url: str):
    if not url:
        return None
    return redis.Redis.from_url(url, decode_responses=True, socket_connect_timeout=2, socket_timeout=2)


def cache_get(url: str, key: str) -> str | None:
    client = redis_client(url)
    if client is None:
        return None
    try:
        return client.get(key)
    except RedisError:
        return None


def cache_set(url: str, key: str, value: str, ttl_seconds: int = 300) -> bool:
    client = redis_client(url)
    if client is None:
        return False
    try:
        client.set(key, value, ex=max(1, ttl_seconds))
        return True
    except RedisError:
        return False


def is_redis_available(url: str) -> bool:
    try:
        with redis.Redis.from_url(
            url,
            socket_connect_timeout=2,
            socket_timeout=2,
        ) as client:
            return bool(client.ping())
    except RedisError:
        return False
