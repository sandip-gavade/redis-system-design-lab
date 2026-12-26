"""
MODULE 05a — Pub/Sub chat.

Terminal 1:  python modules/05-pubsub-streams/pubsub_chat.py listen room:general
Terminal 2:  python modules/05-pubsub-streams/pubsub_chat.py say room:general "hello"
Pattern:     python modules/05-pubsub-streams/pubsub_chat.py listen "room:*"

Pub/Sub facts to say in interviews:
  * Fire-and-forget: if no subscriber is connected, the message is gone.
    Nothing is stored, there are no acks, no replay.
  * A slow subscriber gets its output buffer filled; Redis disconnects it
    (client-output-buffer-limit pubsub) rather than slowing everyone down.
  * Good for: live notifications, cache-invalidation broadcasts, presence.
  * Need durability / replay / consumer groups?  -> Streams (05b) or Kafka.
  * In Redis Cluster, classic PUBLISH goes to every node; Redis 7 "sharded
    pub/sub" (SPUBLISH/SSUBSCRIBE) keeps a channel on one shard.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common import get_redis  # noqa: E402

r = get_redis()


def listen(channel: str):
    p = r.pubsub(ignore_subscribe_messages=True)
    if "*" in channel:
        p.psubscribe(channel)  # pattern subscribe
    else:
        p.subscribe(channel)
    print(f"listening on {channel} (Ctrl+C to stop)", flush=True)
    for msg in p.listen():
        print(f"[{msg['channel']}] {msg['data']}", flush=True)


def say(channel: str, text: str):
    receivers = r.publish(channel, text)
    # PUBLISH returns how many subscribers got it. 0 = message lost.
    print(f"delivered to {receivers} subscriber(s)")


if __name__ == "__main__":
    cmd, channel = sys.argv[1], sys.argv[2]
    listen(channel) if cmd == "listen" else say(channel, " ".join(sys.argv[3:]))
