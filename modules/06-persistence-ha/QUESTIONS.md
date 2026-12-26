# 06 · Interview questions — persistence and high availability

### 1. RDB vs AOF: which would you choose?
**Model answer:** RDB takes periodic point-in-time snapshots by forking the process; files are compact and restarts are fast, but you lose everything since the last snapshot. AOF logs every write; with `appendfsync everysec` you lose at most about a second, at the cost of more disk I/O and bigger files, compacted by background rewrites. For a pure cache I might disable persistence entirely. When Redis holds data I care about, like sessions or a queue, I run AOF everysec plus RDB snapshots for backups. And if data truly can't be lost, Redis shouldn't be its only home.

### 2. Your Redis is full. What happens?
**Model answer:** It depends on `maxmemory-policy`. With the default `noeviction`, writes fail with an OOM error while reads still work, which is right when Redis is a database or queue. For a cache I set `allkeys-lru` or `allkeys-lfu` so Redis evicts the least recently or least frequently used keys. The `volatile-*` policies evict only keys with a TTL, which suits mixed workloads. Eviction is approximate: Redis samples a few keys rather than tracking an exact order. I'd also alert on `used_memory` and `evicted_keys`, since constant eviction means the cache is too small.

### 3. LRU vs LFU?
**Model answer:** LRU evicts what hasn't been touched for the longest time; LFU evicts what's accessed least often, with counters that decay over time. LRU can be fooled by a one-off scan that touches lots of cold keys and pushes hot ones out. LFU protects consistently hot keys. In my lab, a burst of writes within one second made LRU lose the hot keys because its clock is coarse, while LFU kept them. For caches with skewed popularity, LFU is often better.

### 4. How does Redis replication work, and what are its guarantees?
**Model answer:** A replica connects to the primary, gets a full RDB snapshot, then receives a continuous stream of write commands. If the link drops briefly it does a partial resync from the replication backlog. Replication is asynchronous: the primary acknowledges the client before replicas confirm, so on failover the last writes can be lost. `WAIT` can block until N replicas acknowledge, which narrows the gap but isn't full consistency. Replicas serve reads, so reads may be slightly stale.

### 5. Sentinel vs Cluster?
**Model answer:** Sentinel gives high availability for a single primary dataset: three or more Sentinel processes monitor the primary, agree it's down by quorum, promote a replica, and tell clients the new address. It doesn't shard, so all data must fit one node. Cluster shards data across many primaries by 16,384 hash slots, each with replicas and built-in failover. I pick Sentinel when data fits on one machine and I want simplicity, Cluster when I need more memory or write throughput than one node gives, accepting that multi-key operations must stay within one slot.

### 6. What is split-brain, and how does Redis limit it?
**Model answer:** In a network partition, the old primary may keep accepting writes on its side while Sentinel promotes a new primary on the other. When the partition heals, the old primary becomes a replica and its writes are discarded. Setting `min-replicas-to-write 1` and `min-replicas-max-lag 10` makes the primary refuse writes when it can't reach any replica, which limits the loss window. Using an odd number of Sentinels across failure zones avoids ties.

### 7. Why do multi-key commands fail in Cluster, and what are hash tags?
**Model answer:** Each key belongs to a hash slot that lives on one node, and Redis won't do cross-node atomic operations, so `MGET` or a Lua script over keys in different slots returns `CROSSSLOT`. Hash tags fix it: only the part inside braces is hashed, so `cart:{user42}` and `orders:{user42}` land in the same slot. The risk is putting too many keys under one tag and creating a hot shard.
