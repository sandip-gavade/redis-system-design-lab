"""
MODULE 05b — Streams with consumer groups (Redis' mini-Kafka).

    python modules/05-pubsub-streams/streams_orders.py produce 20
    python modules/05-pubsub-streams/streams_orders.py consume c1     # terminal A
    python modules/05-pubsub-streams/streams_orders.py consume c2     # terminal B
    python modules/05-pubsub-streams/streams_orders.py consume c3 --crash
    python modules/05-pubsub-streams/streams_orders.py pending
    python modules/05-pubsub-streams/streams_orders.py reclaim c1

What you will see:
  * c1 and c2 SPLIT the messages (each entry goes to one consumer in a group),
    like partitions-free Kafka consumers.
  * c3 --crash reads but never ACKs -> entries stay in the Pending Entries
    List (PEL). XPENDING shows them; XAUTOCLAIM lets a healthy consumer take
    them over after an idle time. That's at-least-once delivery, so
    handlers must be idempotent.

Streams vs Pub/Sub vs Kafka (one-liner each):
  Pub/Sub  : no storage, no acks.
  Streams  : stored log, IDs, consumer groups, acks, trimming (MAXLEN).
             Limited by one node's memory.
  Kafka    : disk-based, partitioned, huge retention, ordering per partition.
"""
import sys
import time
from pathlib import Path

import redis

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common import get_redis  # noqa: E402

r = get_redis()
STREAM, GROUP = "orders", "billing"


def ensure_group():
    try:
        # id="0" -> group starts from the beginning; "$" -> only new entries.
        r.xgroup_create(STREAM, GROUP, id="0", mkstream=True)
    except redis.ResponseError as e:
        if "BUSYGROUP" not in str(e):
            raise


def produce(n: int):
    for i in range(n):
        # MAXLEN ~ 10000 trims old entries approximately (cheap) so memory stays bounded.
        eid = r.xadd(STREAM, {"order_id": str(i), "amount": str(100 + i)}, maxlen=10_000, approximate=True)
        print("added", eid)


def consume(name: str, crash: bool):
    ensure_group()
    while True:
        # ">" = give me entries never delivered to this group yet. Block up to 5s.
        resp = r.xreadgroup(GROUP, name, {STREAM: ">"}, count=5, block=5000)
        if not resp:
            print(f"[{name}] idle")
            continue
        for _stream, entries in resp:
            for eid, fields in entries:
                print(f"[{name}] processing {eid} {fields}")
                time.sleep(0.3)
                if not crash:
                    r.xack(STREAM, GROUP, eid)  # remove from PEL
        if crash:
            print(f"[{name}] crashing without ACK!")
            return


def pending():
    ensure_group()
    print(r.xpending(STREAM, GROUP))
    for row in r.xpending_range(STREAM, GROUP, min="-", max="+", count=10):
        print(row)


def reclaim(name: str):
    ensure_group()
    # Take over entries idle for > 1 second from dead consumers.
    _next, claimed, *_ = r.xautoclaim(STREAM, GROUP, name, min_idle_time=1000, start_id="0-0", count=50)
    for eid, fields in claimed:
        print(f"[{name}] reclaimed {eid} {fields}")
        r.xack(STREAM, GROUP, eid)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "produce":
        produce(int(sys.argv[2]) if len(sys.argv) > 2 else 10)
    elif cmd == "consume":
        consume(sys.argv[2], "--crash" in sys.argv)
    elif cmd == "pending":
        pending()
    elif cmd == "reclaim":
        reclaim(sys.argv[2])
