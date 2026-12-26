# 02 · Interview questions — rate limiting

### 1. Design a rate limiter for an API: 100 requests per minute per user.
**Model answer:** I'd put it in middleware or the API gateway so it runs before business logic, keyed by API key or user ID. State lives in Redis so every app instance shares the same counters. For a simple version, a fixed-window counter: `INCR rl:<user>:<minute>` with `EXPIRE 60`, reject with HTTP 429 when the count passes 100, and return `X-RateLimit-Remaining` and `Retry-After` headers. If boundary bursts matter, a sliding window or token bucket, implemented in a Lua script so check-and-increment is atomic. If Redis is down, I decide fail-open or fail-closed per endpoint: usually fail-open for normal APIs, fail-closed for login.

### 2. What's wrong with the fixed window?
**Model answer:** The window resets on a clock boundary, so a client can send the full limit at the end of one window and again at the start of the next: twice the limit within a second or two. For most APIs that's acceptable. When it isn't, a sliding window log in a sorted set is exact, and a sliding window counter approximates it by weighting the previous window's count by how much of it overlaps the last 60 seconds.

### 3. Why Lua for the sliding window?
**Model answer:** The algorithm is remove old entries, count, then add if under the limit. Done as separate commands from the app, two requests can both read a count of 99 and both get in. A Lua script runs atomically on the Redis thread, so no other command interleaves. It also saves round trips. With redis-py I use `register_script`, which calls it via `EVALSHA` so the body isn't resent each time. Scripts must stay short because they block Redis while running.

### 4. Explain the token bucket.
**Model answer:** Each client has a bucket with a capacity, say 20 tokens, refilled at a steady rate, say 100 per minute. Each request takes one token; with no tokens it's rejected. It allows short bursts up to the capacity while enforcing the average rate. In Redis I store tokens and last-refill time in a hash, and a Lua script computes refill since last time, caps it at capacity, and takes a token, all atomically. No background job is needed because refill is calculated lazily on each request.

### 5. How does this work with multiple Redis nodes or regions?
**Model answer:** In Redis Cluster, each user's keys hash to one shard, so per-user limits stay atomic; I use hash tags like `rl:{user42}:...` if a script touches several keys. Across regions, a global exact limit needs cross-region coordination, which adds latency, so I'd usually give each region a share of the limit or accept approximate global limiting with async sync. For very hot paths, a local in-memory pre-limiter in each app instance cuts Redis traffic.

### 6. What do you return to the client when it's limited?
**Model answer:** HTTP 429 Too Many Requests with `Retry-After`, plus `X-RateLimit-Limit`, `-Remaining` and `-Reset` headers on every response so well-behaved clients can slow down. Clients should retry with exponential backoff and jitter. I also log and meter rejections so we can spot abuse or a limit that's set too low.
