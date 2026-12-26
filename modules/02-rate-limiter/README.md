# 02 · Rate limiter (fixed window vs sliding window)

**Code:** [`django_app/labs/ratelimit.py`](../../django_app/labs/ratelimit.py) · limit is 10 requests per 60 s.

**Run:**
```bash
docker compose up -d
for i in $(seq 1 12); do curl -s -o /dev/null -w "%{http_code} " localhost:8000/api/fixed/; done; echo
for i in $(seq 1 12); do curl -s -o /dev/null -w "%{http_code} " localhost:8000/api/sliding/; done; echo
docker compose exec redis redis-cli KEYS 'rl:*'        # fine in a lab, never in prod
docker compose exec redis redis-cli ZRANGE rl:sliding:<your-ip> 0 -1 WITHSCORES
```
You should see ten `200`s then `429`s.

**Experiment:** wait until the minute is about to change, send 10 fixed-window requests, then 10 more right after the minute ticks: all 20 pass. Do the same with sliding: only 10 pass.

| Algorithm | Redis structure | Accuracy | Memory per client | Notes |
|---|---|---|---|---|
| Fixed window | String + `INCR`/`EXPIRE` | boundary bursts up to 2× | 1 key | simplest |
| Sliding window log | Sorted set + Lua | exact | 1 member per request | in this repo |
| Sliding window counter | 2 counters, weighted | approximate | 2 keys | good default at scale |
| Token bucket | Hash (tokens, last_refill) + Lua | allows controlled bursts | 1 hash | used by API gateways |
