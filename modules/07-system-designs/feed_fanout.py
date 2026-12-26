"""
MODULE 07b — News feed: fan-out on write vs fan-out on read.

    python modules/07-system-designs/feed_fanout.py demo

FAN-OUT ON WRITE (push): when alice posts, push the post id into every
follower's feed list (LPUSH feed:<follower> + LTRIM to keep 500).
  + Reading a feed is one LRANGE: very fast.
  - A celebrity with 10M followers = 10M writes per post.

FAN-OUT ON READ (pull): store posts per author (ZSET by time); when bob opens
his feed, merge the latest posts of everyone he follows.
  + Cheap writes.
  - Slow reads for people who follow many accounts.

HYBRID (what Twitter/Instagram describe): push for normal users, pull for
celebrities, merge both at read time. This script shows all three.
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common import get_redis  # noqa: E402

r = get_redis()
FEED_LEN = 500
CELEBRITY_THRESHOLD = 3  # tiny number so the demo shows both paths


def follow(user: str, author: str):
    r.sadd(f"following:{user}", author)
    r.sadd(f"followers:{author}", user)


def post(author: str, text: str) -> str:
    pid = str(r.incr("post:next_id"))
    ts = time.time()
    r.hset(f"post:{pid}", mapping={"author": author, "text": text, "ts": ts})
    r.zadd(f"posts:{author}", {pid: ts})  # author timeline (for pull)
    followers = r.smembers(f"followers:{author}")
    if len(followers) < CELEBRITY_THRESHOLD:  # push path
        pipe = r.pipeline()
        for f in followers:
            pipe.lpush(f"feed:{f}", pid)
            pipe.ltrim(f"feed:{f}", 0, FEED_LEN - 1)  # cap memory per user
        pipe.execute()
    return pid


def read_feed(user: str, n: int = 10) -> list[dict]:
    pushed = r.lrange(f"feed:{user}", 0, n - 1)
    pulled = []
    for author in r.smembers(f"following:{user}"):
        if r.scard(f"followers:{author}") >= CELEBRITY_THRESHOLD:  # pull path
            pulled += r.zrevrange(f"posts:{author}", 0, n - 1)
    posts = [r.hgetall(f"post:{pid}") | {"id": pid} for pid in set(pushed + pulled)]
    return sorted(posts, key=lambda p: float(p["ts"]), reverse=True)[:n]


def demo():
    for k in r.scan_iter("*", count=1000):
        if k.split(":")[0] in {"following", "followers", "post", "posts", "feed"}:
            r.delete(k)
    for u in ["bob", "carol", "dave"]:
        follow(u, "celeb")          # celeb has 3 followers -> pull
    follow("bob", "alice")          # alice has 1 follower  -> push
    post("alice", "alice: hello friends")
    post("celeb", "celeb: big announcement")
    for p in read_feed("bob"):
        print(p["id"], p["text"])


if __name__ == "__main__":
    demo()
