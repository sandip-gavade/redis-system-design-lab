"""
MODULE 04 — Distributed lock with SET NX PX and a safe Lua release.

Run two terminals at the same time:
    python modules/04-distributed-lock/lock.py worker-A
    python modules/04-distributed-lock/lock.py worker-B
Only one prints "got the lock" at a time; the other waits / retries.

Then try the BROKEN mode to see why the Lua release matters:
    python modules/04-distributed-lock/lock.py worker-A --unsafe

Key ideas (say these out loud):
  1. ACQUIRE = SET key <random-token> NX PX <ttl>
       NX  -> only set if it doesn't exist (mutual exclusion)
       PX  -> auto-expire so a crashed holder can't block everyone forever
       token -> proves *who* owns the lock
  2. RELEASE must check the token and delete atomically (Lua). A plain DEL
     can delete someone else's lock if yours already expired:
        A acquires (ttl 2s) -> A pauses 3s (GC, slow IO) -> lock expires
        B acquires -> A wakes up and DELs -> B's lock is gone -> C gets in too.
  3. Even with a safe release, TTL-based locks are not perfectly safe if a
     holder pauses past its TTL. For correctness, pair the lock with a
     FENCING TOKEN (monotonic number from INCR) that the storage layer checks.
  4. Redlock = acquire on a majority of N independent Redis nodes. Useful to
     discuss; Martin Kleppmann's critique says use fencing tokens / a
     consensus system (ZooKeeper/etcd) when correctness really matters.
"""
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common import get_redis  # noqa: E402

r = get_redis()

RELEASE_LUA = """
-- Delete the key only if it still holds MY token.
if redis.call('GET', KEYS[1]) == ARGV[1] then
  return redis.call('DEL', KEYS[1])
end
return 0
"""
release_script = r.register_script(RELEASE_LUA)


def acquire(name: str, ttl_ms: int, wait_s: float = 10.0) -> str | None:
    token = uuid.uuid4().hex
    deadline = time.time() + wait_s
    while time.time() < deadline:
        if r.set(f"lock:{name}", token, nx=True, px=ttl_ms):
            return token
        time.sleep(0.05)  # back off; real code adds jitter
    return None


def release(name: str, token: str) -> bool:
    return bool(release_script(keys=[f"lock:{name}"], args=[token]))


def main():
    worker = sys.argv[1] if len(sys.argv) > 1 else "worker"
    unsafe = "--unsafe" in sys.argv
    for i in range(3):
        token = acquire("invoice-42", ttl_ms=2000)
        if not token:
            print(f"[{worker}] gave up waiting")
            continue
        fence = r.incr("fence:invoice-42")  # fencing token: strictly increasing
        print(f"[{worker}] got the lock (fence={fence}), working...")
        # In --unsafe mode we "pause" longer than the TTL to show the bug.
        time.sleep(3 if unsafe else 1)
        if unsafe:
            r.delete("lock:invoice-42")  # BAD: may delete another worker's lock
            print(f"[{worker}] plain DEL done (may have removed someone else's lock!)")
        else:
            ok = release("invoice-42", token)
            print(f"[{worker}] released={ok} (False means my lock had already expired)")
        time.sleep(0.2)


if __name__ == "__main__":
    main()
