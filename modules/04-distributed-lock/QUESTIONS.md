# 04 · Interview questions — distributed locks

### 1. How do you implement a lock with Redis?
**Model answer:** Acquire with `SET lock:<resource> <random-token> NX PX 30000`: NX makes it succeed only if nobody holds it, PX sets an expiry so a crashed client doesn't hold it forever, and the random token identifies the owner. Release with a Lua script that deletes the key only if its value still equals my token, so check and delete are atomic. If acquisition fails, retry with backoff and jitter, or give up and return. For long jobs, a watchdog extends the TTL while the holder is alive.

### 2. Why not just `DEL` the key when done?
**Model answer:** Because my lock may already have expired. Say I take the lock with a 10-second TTL, then a GC pause or slow network stalls me for 15 seconds. The lock expires, another worker acquires it, and when I wake up my `DEL` removes their lock, so a third worker can get in too. Comparing the token first, atomically in Lua, ensures I only remove a lock I still own.

### 3. Is a Redis lock safe for correctness?
**Model answer:** Not fully on its own. Any lease-based lock can fail if the holder pauses longer than the TTL: it still believes it holds the lock while someone else does. Async replication adds another gap: the primary can fail before the lock key reaches the replica that gets promoted. For efficiency locks, like avoiding duplicate cache rebuilds, that's fine. For correctness, like charging a card once, I add a fencing token: a number that increases with every acquisition, which the database checks and rejects if older than the last one it saw. Or I rely on database constraints and idempotency keys.

### 4. What is Redlock, and what's the criticism?
**Model answer:** Redlock acquires the same lock on N independent Redis primaries, usually five, and considers it held if a majority granted it within a time shorter than the TTL. It survives one node failing. Martin Kleppmann argued it still depends on timing assumptions: clock jumps, process pauses and network delays can break safety, and it doesn't provide fencing tokens. Antirez replied it's fine under reasonable assumptions. My takeaway: Redlock for efficiency, and for strict correctness a consensus system like etcd or ZooKeeper with fencing, or a database transaction.

### 5. Where have you needed a distributed lock in practice?
**Model answer:** (Tailor this.) Celery beat or cron jobs running on several instances where only one should run a nightly sync; preventing two workers from processing the same order; and stampede protection, where one request rebuilds an expensive cache entry while the others wait. In each case I'd also make the operation idempotent so a duplicate run does no harm.
