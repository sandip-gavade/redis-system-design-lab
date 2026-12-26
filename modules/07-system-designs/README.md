# 07 · Redis inside bigger system designs

**Code:** [`url_shortener.py`](url_shortener.py) · [`feed_fanout.py`](feed_fanout.py) · [`session_store.py`](session_store.py)

```bash
python modules/07-system-designs/url_shortener.py shorten https://example.com/a/long/path
python modules/07-system-designs/url_shortener.py open <code>
python modules/07-system-designs/url_shortener.py stats <code>
python modules/07-system-designs/feed_fanout.py
python modules/07-system-designs/session_store.py
```

| Design | Redis role | Structures | Source of truth |
|---|---|---|---|
| URL shortener | ID counter, redirect cache, click counts, unique visitors | `INCR`, string + TTL, `INCR`, HyperLogLog | Postgres / DynamoDB |
| News feed | precomputed per-user timelines | list (`LPUSH` + `LTRIM`), sorted set per author | posts table |
| Session store | shared sessions for stateless app servers | hash + sliding `EXPIRE`, set per user | Redis (+ optional DB) |
| Rate limiter | shared counters | string / sorted set + Lua | Redis |
| Leaderboard | live ranking | sorted set | scores table |
| Job queue | broker | list / stream | Redis + idempotent jobs |

**Practice:** pick one design, draw it on paper in 5 minutes, then explain it out loud in 5 minutes using [QUESTIONS.md](QUESTIONS.md).
