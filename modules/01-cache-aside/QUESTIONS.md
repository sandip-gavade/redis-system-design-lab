# 01 · Interview questions — caching

### 1. Why put a cache in front of a database?
**Model answer:** Most systems are read-heavy and a small set of hot data serves most reads. Memory lookups take well under a millisecond, while a database query can take tens of milliseconds and uses connections and CPU that don't scale cheaply. A cache cuts latency, offloads the database so it can handle more writes, and absorbs traffic spikes. The cost is consistency: cached data can be stale, so I choose TTLs and an invalidation strategy based on how fresh each piece of data needs to be.

### 2. Walk me through cache-aside.
**Model answer:** On read, the app checks Redis first. On a hit it returns the value. On a miss it queries the database, writes the result into Redis with a TTL, and returns it. On write, the app updates the database first, then deletes the cache key so the next read reloads fresh data. The cache only holds what's actually requested, and if Redis goes down the app still works, just slower.

### 3. On update, why delete the key instead of updating it?
**Model answer:** If two writers update the database and then the cache, the cache writes can land in the opposite order of the database writes, leaving the old value cached indefinitely. Deleting is idempotent and order doesn't matter: the next reader loads whatever the database now holds. There's still a small race where a slow reader writes an old value after the delete, which is why TTLs stay as a safety net, and some systems use a short delayed second delete.

### 4. How do you choose a TTL?
**Model answer:** It comes from how stale the business can tolerate. A product description can be cached for hours, a price for a minute, a stock count maybe seconds or not at all. Longer TTLs mean higher hit rates but staler data. I add random jitter so keys written together don't expire together, and pair TTLs with explicit invalidation on writes for data that must update quickly.

### 5. What is a cache stampede and how do you prevent it?
**Model answer:** A hot key expires and hundreds of concurrent requests all miss, all query the database for the same row, and the database falls over. Fixes: a mutex so only one request rebuilds the key while others wait or serve the stale value (`SET lock NX PX`); probabilistic early refresh, where requests occasionally refresh a key before it expires; serving stale-while-revalidate with a soft TTL inside the value; and TTL jitter so many keys don't expire at once.

### 6. What's cache penetration, and what's a hot key?
**Model answer:** Penetration is repeated requests for keys that don't exist in the database, often from bots: every request misses and hits the database. Fix it by caching a short-lived "not found" marker, or with a Bloom filter in front. A hot key is one key receiving a huge share of traffic, like a celebrity profile, which overloads one Redis node or shard. Fixes are a small in-process local cache in front of Redis, or replicating the key under several names (`key:1`..`key:N`) and reading a random copy.

### 7. Where would caching go wrong for consistency?
**Model answer:** Read-after-write: a user updates their profile and immediately sees the old one because a replica or cache is behind. Options are deleting the key on write, reading from the primary for that user for a few seconds, or write-through for that data. For money or inventory I don't trust the cache for decisions; I check the source of truth or use atomic Redis operations as the source for that counter.
