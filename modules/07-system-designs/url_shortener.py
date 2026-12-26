"""
MODULE 07a — URL shortener: where Redis fits in a bigger design.

    python modules/07-system-designs/url_shortener.py shorten https://example.com/some/long/path
    python modules/07-system-designs/url_shortener.py open <code>
    python modules/07-system-designs/url_shortener.py stats <code>

Design (say this on a whiteboard):
    client -> API -> [Redis cache] -> [DB: Postgres/DynamoDB]  (source of truth)

  * ID generation: INCR url:next_id gives a unique, monotonically increasing
    number with no coordination; base62-encode it -> short code.
    (Downside: codes are guessable. Fix: add an offset/shuffle, or use a
    random 7-char code with a uniqueness check, or pre-generated key ranges.)
  * Reads >> writes (100:1). Cache code -> url in Redis with a TTL
    (cache-aside). Popular links stay hot; LRU drops the long tail.
  * Click counting: INCR clicks:<code> in Redis (fast), flush to the DB in
    batches with a background job (e.g. Celery beat). Unique visitors:
    PFADD uv:<code> <ip> + PFCOUNT (HyperLogLog, ~12 KB, ~0.81% error).
  * Redis here is a CACHE and a COUNTER, not the system of record. Here we
    fake the DB with a Redis hash so the script stays one file.
"""
import string
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common import get_redis  # noqa: E402

r = get_redis()
ALPHABET = string.digits + string.ascii_letters  # base62
ID_OFFSET = 100_000  # so the first codes aren't "1", "2", "3"


def base62(n: int) -> str:
    out = ""
    while n:
        n, rem = divmod(n, 62)
        out = ALPHABET[rem] + out
    return out or "0"


def shorten(url: str) -> str:
    code = base62(r.incr("url:next_id") + ID_OFFSET)
    r.hset("db:urls", code, url)              # "DB" write (source of truth)
    r.set(f"cache:url:{code}", url, ex=3600)  # warm the cache
    return code


def open_code(code: str, visitor: str = "127.0.0.1") -> str | None:
    url = r.get(f"cache:url:{code}")
    if url is None:                            # cache miss -> DB -> refill
        url = r.hget("db:urls", code)
        if url is None:
            return None
        r.set(f"cache:url:{code}", url, ex=3600)
    pipe = r.pipeline()
    pipe.incr(f"clicks:{code}")
    pipe.pfadd(f"uv:{code}", visitor)
    pipe.execute()
    return url


if __name__ == "__main__":
    cmd, arg = sys.argv[1], sys.argv[2]
    if cmd == "shorten":
        print(shorten(arg))
    elif cmd == "open":
        print(open_code(arg) or "not found")
    elif cmd == "stats":
        print({"clicks": r.get(f"clicks:{arg}"), "unique_visitors": r.pfcount(f"uv:{arg}")})
