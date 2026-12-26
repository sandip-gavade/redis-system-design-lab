# 00 · Interview questions — data types

Answer out loud, ~2 minutes each, no notes. Then compare with the model answer.

### 1. Why is Redis so fast?
**Model answer:** Everything lives in memory, so reads and writes avoid disk seeks. Command execution is single-threaded, which removes locking and context-switch overhead, and an event loop (epoll/kqueue) multiplexes thousands of connections on that one thread. The data structures are purpose-built, like listpacks for small collections and skip lists for sorted sets, so most operations are O(1) or O(log N). Since Redis 6, network I/O can use extra threads, but commands still run one at a time. The trade-off is that one slow command, like `KEYS *` on a big keyspace, blocks everyone.

### 2. Redis is single-threaded. Isn't that a bottleneck?
**Model answer:** The bottleneck for Redis is usually network and memory, not CPU, so one core goes a long way: often 100k+ simple ops per second. Single-threaded execution also gives you atomicity for free: each command, MULTI/EXEC block and Lua script runs without interruption. To scale beyond one core you run more instances: read replicas for read load and Redis Cluster to shard writes. The real risk is long-running commands, so you avoid O(N) commands on big keys and use `SCAN` instead of `KEYS`.

### 3. When would you use a hash instead of a JSON string?
**Model answer:** A JSON string forces read-modify-write of the whole blob to change one field, which costs bandwidth and races between clients. A hash lets me `HSET` or `HINCRBY` a single field atomically. Small hashes are also stored compactly as listpacks. I'd keep JSON when the object is always read and written as a whole, or nested, and a hash when fields are updated independently, like stock counts or session data.

### 4. What does TTL return, and how does Redis actually expire keys?
**Model answer:** `TTL` returns seconds left, `-1` if the key has no expiry and `-2` if it doesn't exist. Redis expires keys two ways: lazily, when a client touches an expired key it is deleted on access, and actively, a background cycle samples keys with TTLs about ten times a second and deletes expired ones, repeating if many were expired. So memory from expired keys is reclaimed gradually, not instantly. Replicas don't expire keys themselves; they wait for the primary's DEL.

### 5. Why should you never run `KEYS *` in production?
**Model answer:** `KEYS` is O(N) over the whole keyspace and runs on the single command thread, so with millions of keys it blocks every other client for seconds, which can trigger timeouts and failovers. `SCAN` gives the same answer incrementally with a cursor, a small batch per call, so other commands interleave. SCAN may return duplicates and doesn't give a snapshot, so the client should handle that.

### 6. How would you count unique visitors per day for 100 million users?
**Model answer:** A set per day would be exact but costs memory per member, gigabytes at that scale. A HyperLogLog uses about 12 KB per key regardless of cardinality, with roughly 0.81% standard error: `PFADD uv:2026-12-26 <user>` and `PFCOUNT`. `PFMERGE` combines days into a weekly number. If I need exact counts for known integer user IDs, a bitmap with `SETBIT` and `BITCOUNT` is about 12 MB per day for 100M users and supports AND/OR across days.

### 7. Sorted set internals: what's the complexity of ZADD and ZRANGE?
**Model answer:** A large sorted set is a skip list plus a hash table: the hash gives O(1) score lookup by member, the skip list keeps order. `ZADD` and `ZREM` are O(log N), `ZRANK` is O(log N), and `ZRANGE` is O(log N + M) where M is the number of returned items. Small sorted sets (under 128 entries by default) use a compact listpack instead, which is memory efficient and fast at that size.
