# 06 · Persistence, eviction, replication, Sentinel, Cluster

**Code:** [`persistence_demo.sh`](persistence_demo.sh) · [`eviction_demo.py`](eviction_demo.py) · [`docker-compose.ha.yml`](docker-compose.ha.yml) · [`sentinel.conf`](sentinel.conf)

## A. RDB vs AOF
```bash
docker compose up -d
sh modules/06-persistence-ha/persistence_demo.sh
```

| | RDB (snapshot) | AOF (append-only file) |
|---|---|---|
| What | point-in-time dump via `fork()` | log of every write command |
| Data loss on crash | since last snapshot (minutes) | ≤ 1 s with `appendfsync everysec` |
| File size / restart speed | small, fast restore | bigger, slower replay (rewrite compacts it) |
| Cost | fork can spike memory (copy-on-write) | more disk I/O |
| Typical | backups, replicas | when you care about recent writes |
Production often runs both; Redis 7 AOF includes an RDB preamble for fast loading.

## B. Eviction
```bash
python modules/06-persistence-ha/eviction_demo.py               # allkeys-lfu keeps the 5 hot keys
python modules/06-persistence-ha/eviction_demo.py allkeys-lru   # loses them: LRU clock is ~1 s coarse
python modules/06-persistence-ha/eviction_demo.py noeviction    # writes fail with OOM
```

## C. Replication + Sentinel failover
```bash
F=modules/06-persistence-ha/docker-compose.ha.yml
docker compose -f $F up -d
docker compose -f $F exec sentinel-1 redis-cli -p 26379 SENTINEL get-master-addr-by-name mymaster
docker compose -f $F exec redis-primary redis-cli SET k v
docker compose -f $F exec redis-replica-1 redis-cli GET k          # replicated
docker compose -f $F exec redis-replica-1 redis-cli INFO replication
docker compose -f $F stop redis-primary
sleep 15
docker compose -f $F exec sentinel-1 redis-cli -p 26379 SENTINEL get-master-addr-by-name mymaster  # a replica now
docker compose -f $F start redis-primary   # old primary rejoins as a replica
docker compose -f $F down
```

## D. Cluster (concept + optional demo)
Redis Cluster splits the keyspace into **16,384 hash slots** (`CRC16(key) % 16384`) spread over primaries, each with replicas. Clients get `MOVED` redirects and cache the slot map. Multi-key commands work only if keys share a slot: use hash tags like `cart:{user42}` and `orders:{user42}`.
```bash
# Optional: one container running 6 nodes (3 primaries + 3 replicas)
docker run -d --name lab-cluster -p 7100-7105:7100-7105 grokzen/redis-cluster:latest  # community image
docker exec -it lab-cluster redis-cli -c -p 7100 CLUSTER INFO
docker exec -it lab-cluster redis-cli -c -p 7100 CLUSTER KEYSLOT user:42
```

| | Replication only | + Sentinel | Cluster |
|---|---|---|---|
| Read scaling | yes | yes | yes |
| Automatic failover | no | yes | yes |
| Write scaling / sharding | no | no | yes |
| Multi-key ops | any | any | same slot only |
