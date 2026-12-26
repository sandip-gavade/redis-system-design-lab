"""
MODULE 06b — Watch eviction happen.

The main docker-compose starts Redis with --maxmemory 100mb and
--maxmemory-policy allkeys-lru. This script:
  1. lowers maxmemory to 5mb (CONFIG SET, runtime only),
  2. writes ~20 MB of keys,
  3. shows evicted_keys from INFO stats and how many keys survived,
  4. reads 5 "hot" keys over and over during the load, then checks if they survived.

    python modules/06-persistence-ha/eviction_demo.py               # allkeys-lfu: hot keys survive
    python modules/06-persistence-ha/eviction_demo.py allkeys-lru   # hot keys often evicted! why?
    python modules/06-persistence-ha/eviction_demo.py noeviction    # writes fail with OOM

Why does LRU lose the hot keys here? Redis' LRU clock has ~1 second resolution,
and this script writes 20k keys in about a second, so every key looks equally
"recent". LFU counts accesses, so the hot keys win. Good interview story:
"for a cache with a few very hot keys, allkeys-lfu beats allkeys-lru".

Policies to know:
  noeviction      -> writes fail with OOM (default; right for a primary DB / queue)
  allkeys-lru     -> evict least-recently-used of ALL keys (classic cache)
  allkeys-lfu     -> evict least-FREQUENTLY-used (better for skewed hot keys)
  volatile-lru/lfu/ttl/random -> only keys that HAVE a TTL are candidates
  allkeys-random  -> rarely the right answer
Redis LRU/LFU is APPROXIMATE: it samples maxmemory-samples keys (default 5).
"""
import sys
from pathlib import Path

import redis

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common import get_redis  # noqa: E402

r = get_redis()
policy = sys.argv[1] if len(sys.argv) > 1 else "allkeys-lfu"

original = r.config_get("maxmemory")["maxmemory"]
original_policy = r.config_get("maxmemory-policy")["maxmemory-policy"]
r.config_set("maxmemory", "5mb")
r.config_set("maxmemory-policy", policy)
before = int(r.info("stats")["evicted_keys"])

for i in range(5):
    r.set(f"evict:hot:{i}", "x" * 100)

payload = "x" * 1000  # 1 KB values
errors = 0
try:
    for i in range(20_000):
        try:
            r.set(f"evict:cold:{i}", payload)
        except redis.exceptions.ResponseError as e:  # OOM under noeviction
            errors += 1
            if errors == 1:
                print("first write error:", e)
        if i % 100 == 0:
            for h in range(5):
                r.get(f"evict:hot:{h}")  # keep hot keys "recently used"
    after = int(r.info("stats")["evicted_keys"])
    cold_left = sum(1 for _ in r.scan_iter("evict:cold:*", count=1000))
    hot_left = sum(r.exists(f"evict:hot:{h}") for h in range(5))
    print(f"policy={policy} evicted={after - before} cold_keys_left={cold_left} hot_keys_left={hot_left}/5 write_errors={errors}")
finally:
    # Clean up and restore the original settings.
    r.config_set("maxmemory-policy", "allkeys-lru")
    for k in r.scan_iter("evict:*", count=1000):
        r.delete(k)
    r.config_set("maxmemory", original)
    r.config_set("maxmemory-policy", original_policy)
