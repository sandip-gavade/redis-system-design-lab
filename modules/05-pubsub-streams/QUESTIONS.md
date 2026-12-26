# 05 · Interview questions — messaging

### 1. Redis Pub/Sub vs Streams: when do you use which?
**Model answer:** Pub/Sub is fire-and-forget fan-out: a message goes to whoever is subscribed right now and is not stored, so a disconnected subscriber misses it. That's fine for live UI updates, presence, or broadcasting "invalidate this key" to app servers. Streams are an append-only log stored in Redis: consumers read by ID, can catch up after downtime, and consumer groups split work and track acknowledgements. I use Streams when losing a message matters, like order or email jobs.

### 2. How do consumer groups and acknowledgements work?
**Model answer:** A group has a last-delivered ID and a Pending Entries List. `XREADGROUP ... >` gives each consumer entries nobody in the group has received yet, so the work is split. Each delivered entry sits in the PEL until the consumer calls `XACK`. If a consumer crashes, its entries stay pending; `XPENDING` shows them and `XAUTOCLAIM` lets another consumer take entries idle longer than a threshold. That gives at-least-once delivery, so handlers must be idempotent, and I move entries delivered too many times to a dead-letter stream.

### 3. Would you use Redis Streams or Kafka for an event pipeline?
**Model answer:** Streams if I already run Redis, volumes are moderate, retention is short and I want low latency and simple ops. Kafka when I need large retention on disk, replay days of history, very high throughput across partitions, many independent consumer groups and a rich ecosystem like Connect and stream processing. Streams are limited by one node's memory per stream and have weaker durability guarantees, since replication is asynchronous.

### 4. How would you build a chat system's real-time layer with Redis?
**Model answer:** Clients hold WebSocket connections to a fleet of gateway servers. When a user sends a message, the API writes it to the database, the source of history, then publishes to a channel per conversation or per recipient. Each gateway subscribes to channels for users connected to it and pushes to their sockets. Offline users get it from history or push notifications. Presence can be a key with a short TTL refreshed by heartbeats. If I can't afford to lose a real-time delivery, I'd use a stream per user or a proper broker instead of Pub/Sub.

### 5. Can a list be a job queue? What's the catch?
**Model answer:** Yes: producers `LPUSH`, workers `BRPOP`. This is roughly what Celery's Redis broker does. The catch is reliability: once popped, if the worker crashes the job is gone. The reliable pattern is `BLMOVE` into a per-worker processing list and removing it when done, with a reaper re-queuing stuck jobs. Streams give you that bookkeeping built in.
