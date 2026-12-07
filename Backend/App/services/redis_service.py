import redis
from redis.exceptions import RedisError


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
