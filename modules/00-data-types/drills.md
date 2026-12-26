# Module 00 — redis-cli drills

Open a CLI: `docker compose exec redis redis-cli`
Type each command, predict the answer **before** pressing Enter, then check.

## Strings (counters, cache values, flags)
```redis
SET user:1:name "Sandip"
GET user:1:name
SET page:views 0
INCR page:views            # atomic: safe with many clients
INCRBY page:views 10
SET otp:42 "839201" EX 30  # value + TTL in one command
TTL otp:42                 # seconds left; -1 = no TTL, -2 = key gone
SET lock:job "me" NX PX 5000   # only if absent (module 04)
MSET a 1 b 2 c 3
MGET a b c                 # one round trip for many keys
```

## Lists (queues, recent items)
```redis
LPUSH recent:1 "p1" "p2" "p3"   # push to the head
LRANGE recent:1 0 -1
LTRIM recent:1 0 1              # keep only the newest 2 (capped list)
RPUSH jobs "j1" "j2"
LPOP jobs                       # FIFO queue: RPUSH + LPOP
BLPOP jobs 5                    # block up to 5s waiting for work
```

## Hashes (objects / rows)
```redis
HSET product:1 name "Phone" price 20000 stock 5
HGET product:1 price
HINCRBY product:1 stock -1
HGETALL product:1
HDEL product:1 stock
```

## Sets (unique members, tags, "who liked")
```redis
SADD likes:post:9 alice bob carol
SADD likes:post:9 alice          # returns 0: already there
SISMEMBER likes:post:9 bob
SCARD likes:post:9
SADD likes:post:10 bob dave
SINTER likes:post:9 likes:post:10   # liked both
SUNION likes:post:9 likes:post:10
```

## Sorted sets (rankings, time-ordered data, rate limiting)
```redis
ZADD lb 50 alice 70 bob 60 carol
ZREVRANGE lb 0 -1 WITHSCORES    # highest first
ZINCRBY lb 25 alice
ZREVRANK lb alice               # 0-based rank
ZRANGEBYSCORE lb 55 100
ZREMRANGEBYSCORE lb -inf 55     # drop low scores
```

## Expiry and inspection
```redis
EXPIRE user:1:name 60
PERSIST user:1:name             # remove the TTL
TYPE lb
OBJECT ENCODING lb              # listpack (small) vs skiplist (big)
SCAN 0 MATCH user:* COUNT 100   # never use KEYS * in production
MEMORY USAGE product:1
INFO memory
```

## Bonus types (know they exist)
```redis
PFADD uv:today 1.1.1.1 2.2.2.2 1.1.1.1
PFCOUNT uv:today                # HyperLogLog: approximate unique count
SETBIT active:2026-12-26 42 1   # bitmap: user 42 was active
BITCOUNT active:2026-12-26
GEOADD shops 73.85 18.52 pune 74.24 16.70 kolhapur
GEODIST shops pune kolhapur km
```
