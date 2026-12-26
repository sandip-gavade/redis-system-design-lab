# Redis System Design Lab

Hands-on Redis practice for system design interviews. Every module has runnable code
(the comments are the documentation), a short README, and a `QUESTIONS.md` with
interview questions and model answers you can say out loud in about 2 minutes.

**The loop for each module:** build it → break it → explain it out loud → recall it on day 1, 3, 7 and 14 ([RECALL.md](RECALL.md)).

## Quick start
```bash
docker compose up -d                      # Redis on :6379, Django on :8000
docker compose --profile ui up -d         # optional: Redis Insight on :5540
curl -s localhost:8000/ | python3 -m json.tool

# Standalone scripts (modules 04-07) run on your machine against the same Redis:
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python modules/04-distributed-lock/lock.py worker-A
```
Inside Docker instead: `docker compose exec -e REDIS_URL=redis://redis:6379/0 web python modules/07-system-designs/session_store.py`

## Modules
| # | Module | What you build | Where the code is |
|---|---|---|---|
| 00 | [Data types](modules/00-data-types/) | redis-cli drills for every type + TTL | `modules/00-data-types/drills.md` |
| 01 | [Cache-aside](modules/01-cache-aside/) | cache a slow Django view, invalidate on write | `django_app/labs/cache_aside.py` |
| 02 | [Rate limiter](modules/02-rate-limiter/) | fixed window vs sliding window (ZSET + Lua) | `django_app/labs/ratelimit.py` |
| 03 | [Leaderboard](modules/03-leaderboard/) | top N, rank, neighbours with a sorted set | `django_app/labs/leaderboard.py` |
| 04 | [Distributed lock](modules/04-distributed-lock/) | SET NX PX, safe Lua release, fencing token | `modules/04-distributed-lock/lock.py` |
| 05 | [Pub/Sub + Streams](modules/05-pubsub-streams/) | chat over Pub/Sub, order queue with consumer groups | `modules/05-pubsub-streams/` |
| 06 | [Persistence + HA](modules/06-persistence-ha/) | RDB vs AOF, eviction, replication + Sentinel failover | `modules/06-persistence-ha/` |
| 07 | [System designs](modules/07-system-designs/) | URL shortener, news feed fan-out, session store | `modules/07-system-designs/` |

## Suggested order (about 2 weeks, 1 hour a day)
| Day | Do | Then say out loud |
|---|---|---|
| 1 | 00 drills | 00 Q1–Q4 |
| 2 | 01 cache-aside | 01 Q1–Q4 |
| 3 | 01 experiments (stampede) | 01 Q5–Q7 |
| 4 | 02 rate limiter | 02 all |
| 5 | 03 leaderboard | 03 all |
| 6 | 04 lock, incl. `--unsafe` | 04 all |
| 7 | 05 Pub/Sub + Streams | 05 all |
| 8 | 06 persistence + eviction | 06 Q1–Q3 |
| 9 | 06 Sentinel failover | 06 Q4–Q7 |
| 10–11 | 07 designs | 07 all, whiteboard one design |
| 12–14 | recall rounds only | mixed questions, no notes |

## Repo layout
```
docker-compose.yml       Redis (AOF on, maxmemory 100mb, allkeys-lru) + Django + optional Redis Insight
Dockerfile, requirements.txt
common.py                shared Redis client for standalone scripts (reads REDIS_URL)
django_app/              tiny Django project; modules 01-03 live in django_app/labs/
modules/NN-*/            README.md, QUESTIONS.md and scripts per module
RECALL.md                spaced-recall tracker
```

## Tips for speaking practice
- Record yourself on your phone. Two minutes per question, then play it back once.
- Structure every answer: **what it is → how it works → trade-off → when you'd use it**.
- Score yourself in RECALL.md: 1 = blanked, 2 = shaky, 3 = clear and complete.
