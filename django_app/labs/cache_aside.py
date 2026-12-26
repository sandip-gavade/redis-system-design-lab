"""
MODULE 01 — Cache-aside (a.k.a. lazy loading) with invalidation.

Flow on READ:
    1. Look in Redis            -> HIT?  return it  (fast path, ~1 ms)
    2. MISS -> read from the DB (slow path, here faked with sleep(1))
    3. Write the result into Redis with a TTL, then return it

Flow on WRITE:
    1. Update the DB (source of truth)
    2. DELETE the cache key (don't try to "update" the cache)

Why delete instead of update on write?
    Two concurrent writers can update the cache in the wrong order and leave
    stale data forever. Deleting means the next reader reloads the fresh row.
    The TTL is your safety net if a delete is ever missed.

Things to try (and to talk about in interviews):
    * curl twice, compare "source" and "ms" in the JSON.
    * redis-cli: GET product:1 ; TTL product:1
    * POST to /update/, then GET again -> you see a MISS, then fresh data.
    * Comment out the delete in product_update() and watch stale reads.
"""
import json
import random
import time

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from .redis_client import r

CACHE_TTL_SECONDS = 60

# Pretend database. In a real app this is Postgres via the ORM.
FAKE_DB: dict[int, dict] = {}


def _key(pid: int) -> str:
    # Namespaced keys ("object-type:id") keep the keyspace readable and let
    # you SCAN by prefix. Add a version ("v2:product:1") when the shape changes.
    return f"product:{pid}"


def _db_read(pid: int) -> dict:
    time.sleep(1)  # simulate a slow query / remote service
    return FAKE_DB.setdefault(pid, {"id": pid, "name": f"Product {pid}", "price": 100})


def product_uncached(request, pid: int):
    t0 = time.perf_counter()
    data = _db_read(pid)
    return JsonResponse({"source": "db", "ms": round((time.perf_counter() - t0) * 1000), "data": data})


def product_cached(request, pid: int):
    t0 = time.perf_counter()
    cached = r.get(_key(pid))
    if cached is not None:
        source, data = "cache", json.loads(cached)
    else:
        source, data = "db", _db_read(pid)
        # Add jitter to the TTL so thousands of keys written at the same moment
        # don't all expire together (avoids a "thundering herd" on the DB).
        ttl = CACHE_TTL_SECONDS + random.randint(0, 10)
        r.set(_key(pid), json.dumps(data), ex=ttl)
    return JsonResponse({"source": source, "ms": round((time.perf_counter() - t0) * 1000), "data": data})


@csrf_exempt
def product_update(request, pid: int):
    if request.method != "POST":
        return JsonResponse({"error": "POST only"}, status=405)
    row = FAKE_DB.setdefault(pid, {"id": pid, "name": f"Product {pid}", "price": 100})
    row["price"] = int(request.POST.get("price", row["price"] + 10))
    # 1) DB first (source of truth) ... 2) then invalidate the cache.
    r.delete(_key(pid))
    return JsonResponse({"updated": row, "cache": "invalidated"})
