# 04 · Distributed lock

**Code:** [`lock.py`](lock.py)

**Run** (two terminals, at the same time; repo root, Redis up, `pip install -r requirements.txt`):
```bash
python modules/04-distributed-lock/lock.py worker-A
python modules/04-distributed-lock/lock.py worker-B
```
The two workers take turns; the fence number keeps going up.

**See the bug:** run both with `--unsafe`. Each worker holds the lock longer than its 2 s TTL and then uses a plain `DEL`, so it can delete the *other* worker's lock.

| Piece | Why |
|---|---|
| `SET key token NX` | only one holder at a time |
| `PX ttl` | a crashed holder can't block forever |
| random `token` | release only your own lock |
| Lua `GET == token then DEL` | check-and-delete in one atomic step |
| fencing token (`INCR`) | storage rejects writes from a holder whose lock already expired |
| Redlock | majority of N independent nodes; debated, know both sides |
