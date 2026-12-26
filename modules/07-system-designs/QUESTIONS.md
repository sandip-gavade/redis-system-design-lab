# 07 · Interview questions — Redis in system design

### 1. Design a URL shortener. Where does Redis fit?
**Model answer:** Requirements first: about 100 million new links a month, reads around 100 times writes, redirects under 50 ms. Writes go through an API that generates a short code and stores code-to-URL in a database like Postgres or DynamoDB. For codes I can use a Redis `INCR` counter encoded in base62 with an offset, or random 7-character codes with a uniqueness check if I don't want them guessable. Redirects check a Redis cache first, cache-aside with a TTL, and LRU keeps the popular links hot. Click counts are `INCR` in Redis, flushed to the database in batches by a background job, and unique visitors are a HyperLogLog per link. Redis is the cache and counter, not the source of truth.

### 2. Design a Twitter-style home timeline.
**Model answer:** Two approaches. Fan-out on write: when someone posts, push the post ID onto each follower's timeline list in Redis, trimmed to the latest few hundred, so reading a timeline is a single `LRANGE`. Fan-out on read: store posts per author and merge at read time. Fan-out on write is great for normal users but explodes for celebrities with millions of followers, so I'd go hybrid: push for regular authors, and at read time merge in recent posts from the few celebrities a user follows. Post bodies live in the database and a cache; timelines only hold IDs to save memory.

### 3. How would you store sessions for a horizontally scaled Django app?
**Model answer:** Keep app servers stateless and put sessions in Redis: a random session ID in a secure cookie, a hash `session:<id>` with user data, and a TTL refreshed on each request for sliding expiry. Django supports this with the cache session backend and the built-in Redis cache. Any instance can serve any request, and deploys don't log people out. To support "log out everywhere" I keep a set of session IDs per user. I'd run Redis with replication and AOF, or use the `cached_db` backend so the database is a fallback.

### 4. What should NOT go in Redis?
**Model answer:** Data where loss is unacceptable and that has no other home, like payments, unless I accept Redis' async replication trade-offs. Large blobs like files or images, which waste expensive memory and block the thread when moved; those go to object storage. Data that needs complex queries, joins or ad-hoc filtering. And unbounded collections without trimming or TTLs, which eventually fill memory.

### 5. How do you size a Redis deployment?
**Model answer:** Estimate key count times average key-plus-value size plus overhead, roughly 50 to 100 bytes per key, then add headroom: about 2× when persistence forks, since copy-on-write can double memory under heavy writes. For throughput, a single node handles around 100k simple ops per second, so I divide peak ops by that with a safety margin. If memory or throughput exceeds one node, I move to Cluster. I monitor `used_memory`, hit ratio (`keyspace_hits / (hits + misses)`), evictions, latency and slow log.

### 6. Tell me about a time you used Redis in production.
**Model answer:** (Write your own, using STAR.) Situation: e.g. a Django + Celery app where a report endpoint took 3 seconds. Task: get p95 under 300 ms. Action: cache-aside on the expensive query with a 5-minute TTL and invalidation on writes; Redis also as the Celery broker; a lock so only one worker rebuilt the cache. Result: give a number, and one thing you'd do differently, like adding TTL jitter after seeing a stampede.
