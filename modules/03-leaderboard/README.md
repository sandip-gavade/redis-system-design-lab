# 03 · Leaderboard with sorted sets

**Code:** [`django_app/labs/leaderboard.py`](../../django_app/labs/leaderboard.py)

**Run:**
```bash
docker compose up -d
for p in alice bob carol dave erin; do
  curl -s -X POST -d "player=$p&points=$((RANDOM % 100))" localhost:8000/leaderboard/score/; echo
done
curl -s localhost:8000/leaderboard/top/?n=3
curl -s localhost:8000/leaderboard/rank/carol/     # rank + neighbours
docker compose exec redis redis-cli ZREVRANGE lb:global 0 -1 WITHSCORES
```

**Experiments**
1. Build a daily board `lb:2026-12-26` with `EXPIRE` of 8 days, then a weekly one: `ZUNIONSTORE lb:week 7 lb:day1 ... lb:day7`.
2. Add 1,000,000 members with a pipeline and time `ZREVRANK`. It stays O(log N).
3. Make ties go to whoever scored first: score = `points * 1e10 + (MAX_TS - now)`.

| Operation | Command | Complexity |
|---|---|---|
| add points | `ZINCRBY` | O(log N) |
| top N | `ZREVRANGE 0 N-1 WITHSCORES` | O(log N + N) |
| my rank | `ZREVRANK` | O(log N) |
| my score | `ZSCORE` | O(1) |
| players in a score range | `ZRANGEBYSCORE` / `ZCOUNT` | O(log N + M) |
