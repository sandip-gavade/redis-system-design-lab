"""
Shared Redis connection helper used by every standalone module script.

Why one helper?
  * One place to read REDIS_URL, so scripts work both on your Mac
    (redis://localhost:6379/0) and inside the docker network (redis://redis:6379/0).
  * decode_responses=True makes redis-py return str instead of bytes,
    which keeps the lab code readable. In production you sometimes keep
    bytes (e.g. for pickled/binary payloads).
"""
import os

import redis


def get_redis(url: str | None = None) -> redis.Redis:
    url = url or os.environ.get("REDIS_URL", "redis://localhost:6379/0")
    # redis-py keeps a connection pool per client object, so create the
    # client once and reuse it (don't open a new connection per request).
    return redis.Redis.from_url(url, decode_responses=True)
