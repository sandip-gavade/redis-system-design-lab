# 00 · Data types and TTL

**Goal:** know which structure to reach for, and its big-O, without thinking.

**Run:** `docker compose up -d redis` then `docker compose exec redis redis-cli` and work through [drills.md](drills.md).

| Type | Think of it as | Typical use | Key commands |
|---|---|---|---|
| String | a value up to 512 MB | cache entry, counter, flag, lock | `SET … EX/NX/PX`, `GET`, `INCR` |
| List | linked list / deque | queue, recent N items | `LPUSH`, `RPOP`, `BLPOP`, `LTRIM` |
| Hash | small dict / row | object fields, sessions | `HSET`, `HGET`, `HINCRBY` |
| Set | unique bag | tags, likes, dedupe | `SADD`, `SISMEMBER`, `SINTER` |
| Sorted set | set ordered by score | leaderboard, sliding window, timelines | `ZADD`, `ZREVRANGE`, `ZRANGEBYSCORE` |
| Stream | append-only log | event queue with acks | `XADD`, `XREADGROUP`, `XACK` |
| HyperLogLog | approx. unique counter | unique visitors | `PFADD`, `PFCOUNT` |
| Bitmap | bit array over a string | daily active flags | `SETBIT`, `BITCOUNT` |

Then answer [QUESTIONS.md](QUESTIONS.md) out loud.
