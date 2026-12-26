"""
MODULE 02 — Rate limiting: fixed window vs sliding window.

FIXED WINDOW  (INCR + EXPIRE)
    key = rl:fixed:<client>:<current minute>
    INCR it; on the first hit set EXPIRE 60. Block when count > LIMIT.
    + O(1), tiny memory.
    - Burst at the boundary: 10 requests at 12:00:59 and 10 at 12:01:00 = 20
      requests in 2 seconds even though the "limit" is 10/minute.

SLIDING WINDOW LOG  (sorted set + Lua)
    key = rl:sliding:<client>, members = request ids, score = timestamp (ms)
    1. ZREMRANGEBYSCORE drop entries older than now - window
    2. ZCARD count what's left
    3. if count < LIMIT -> ZADD this request
    Done inside ONE Lua script so the check-then-add is atomic: no two
    concurrent requests can both see "9" and both get in.
    + Exact, no boundary burst.
    - Memory grows with LIMIT per client (one member per request).
    (Mention the "sliding window counter" and "token bucket" as the
     memory-cheap middle grounds in interviews.)

Try:
    for i in $(seq 1 15); do curl -s localhost:8000/api/fixed/; echo; done
    for i in $(seq 1 15); do curl -s localhost:8000/api/sliding/; echo; done
"""
import time
import uuid

from django.http import JsonResponse

from .redis_client import r

LIMIT = 10
WINDOW_SECONDS = 60

SLIDING_LUA = """
-- KEYS[1] = zset key
-- ARGV[1] = now (ms), ARGV[2] = window (ms), ARGV[3] = limit, ARGV[4] = member id
local key    = KEYS[1]
local now    = tonumber(ARGV[1])
local window = tonumber(ARGV[2])
local limit  = tonumber(ARGV[3])

redis.call('ZREMRANGEBYSCORE', key, 0, now - window)   -- forget old hits
local count = redis.call('ZCARD', key)
if count < limit then
  redis.call('ZADD', key, now, ARGV[4])
  redis.call('PEXPIRE', key, window)                    -- idle clients cost nothing
  return {1, limit - count - 1}
end
return {0, 0}
"""
# register_script caches the script with SCRIPT LOAD and calls it by SHA
# (EVALSHA), so the script body isn't sent over the wire every time.
_sliding = r.register_script(SLIDING_LUA)


def _client_id(request) -> str:
    # Real systems use API key / user id; IP is good enough for the lab.
    return request.META.get("REMOTE_ADDR", "anon")


def fixed_window(client: str) -> tuple[bool, int]:
    window = int(time.time() // WINDOW_SECONDS)
    key = f"rl:fixed:{client}:{window}"
    # Pipeline = send both commands in one round trip. MULTI/EXEC (transaction=True)
    # makes them atomic so we never end up with a counter that has no TTL.
    pipe = r.pipeline(transaction=True)
    pipe.incr(key)
    pipe.expire(key, WINDOW_SECONDS)
    count, _ = pipe.execute()
    return count <= LIMIT, max(LIMIT - count, 0)


def sliding_window(client: str) -> tuple[bool, int]:
    now_ms = int(time.time() * 1000)
    allowed, remaining = _sliding(
        keys=[f"rl:sliding:{client}"],
        args=[now_ms, WINDOW_SECONDS * 1000, LIMIT, f"{now_ms}-{uuid.uuid4().hex[:8]}"],
    )
    return bool(allowed), int(remaining)


def _respond(allowed: bool, remaining: int, algo: str):
    status = 200 if allowed else 429  # 429 Too Many Requests
    resp = JsonResponse({"algo": algo, "allowed": allowed, "remaining": remaining}, status=status)
    resp["X-RateLimit-Limit"] = str(LIMIT)
    resp["X-RateLimit-Remaining"] = str(remaining)
    return resp


def fixed_window_view(request):
    return _respond(*fixed_window(_client_id(request)), "fixed-window")


def sliding_window_view(request):
    return _respond(*sliding_window(_client_id(request)), "sliding-window-log")
