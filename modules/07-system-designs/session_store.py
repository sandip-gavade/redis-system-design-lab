"""
MODULE 07c — Session store.

    python modules/07-system-designs/session_store.py

Why Redis for sessions:
  * Stateless app servers: any instance can serve any user, so you can scale
    horizontally and deploy without logging people out.
  * Sliding expiry: EXPIRE on every request keeps active users logged in.
  * One HASH per session lets you update one field (HSET) without
    rewriting the whole blob.
Django: SESSION_ENGINE = "django.contrib.sessions.backends.cache" with
CACHES -> django.core.cache.backends.redis.RedisCache (built in since Django 4.0).
Trade-off to mention: if Redis loses data, users get logged out; use
replication + AOF, or "cached_db" engine to fall back to the DB.
"""
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common import get_redis  # noqa: E402

r = get_redis()
TTL = 30 * 60  # 30 minutes of inactivity


def login(user_id: str) -> str:
    sid = secrets.token_urlsafe(24)  # unguessable session id -> cookie
    r.hset(f"session:{sid}", mapping={"user_id": user_id, "cart_items": 0})
    r.expire(f"session:{sid}", TTL)
    r.sadd(f"user_sessions:{user_id}", sid)  # to "log out of all devices"
    return sid


def touch(sid: str) -> dict | None:
    data = r.hgetall(f"session:{sid}")
    if not data:
        return None
    r.expire(f"session:{sid}", TTL)  # sliding expiration
    return data


def logout_everywhere(user_id: str):
    for sid in r.smembers(f"user_sessions:{user_id}"):
        r.delete(f"session:{sid}")
    r.delete(f"user_sessions:{user_id}")


if __name__ == "__main__":
    sid = login("sandip")
    r.hincrby(f"session:{sid}", "cart_items", 2)
    print("session:", touch(sid), "ttl:", r.ttl(f"session:{sid}"))
    logout_everywhere("sandip")
    print("after logout:", touch(sid))
