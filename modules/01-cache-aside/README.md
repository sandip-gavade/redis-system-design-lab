# 01 · Cache-aside + invalidation

**Code:** [`django_app/labs/cache_aside.py`](../../django_app/labs/cache_aside.py)

**Run:**
```bash
docker compose up -d
curl -s localhost:8000/products/1/slow/   # always ~1000 ms ("DB")
curl -s localhost:8000/products/1/        # 1st: source=db ~1000 ms
curl -s localhost:8000/products/1/        # 2nd: source=cache ~0 ms
curl -s -X POST -d price=150 localhost:8000/products/1/update/   # DB write + DEL
curl -s localhost:8000/products/1/        # miss again, fresh price
docker compose exec redis redis-cli TTL product:1
```

**Experiments**
1. Comment out `r.delete(...)` in `product_update` and watch stale reads until the TTL ends.
2. Set `CACHE_TTL_SECONDS = 5` and watch keys expire.
3. Hit `/products/1/` with `ab -n 200 -c 20` right after an update: how many requests reach the DB? (That's a cache stampede, see Q5.)

| Pattern | Who loads the cache | Write path | Good for |
|---|---|---|---|
| Cache-aside | app on miss | write DB, delete key | general read-heavy apps (default choice) |
| Read-through | cache library on miss | same as above | when a library/proxy owns loading |
| Write-through | app writes cache + DB together | both, synchronously | read-after-write freshness |
| Write-behind | app writes cache, DB later | async flush | write-heavy, can tolerate loss |
