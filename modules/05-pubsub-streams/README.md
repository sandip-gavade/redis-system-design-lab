# 05 · Pub/Sub chat and Streams with consumer groups

**Code:** [`pubsub_chat.py`](pubsub_chat.py) · [`streams_orders.py`](streams_orders.py)

**Pub/Sub:**
```bash
python modules/05-pubsub-streams/pubsub_chat.py listen room:general     # terminal 1
python modules/05-pubsub-streams/pubsub_chat.py say room:general hi     # terminal 2
python modules/05-pubsub-streams/pubsub_chat.py say room:empty hi       # "delivered to 0": lost
```

**Streams:**
```bash
python modules/05-pubsub-streams/streams_orders.py produce 20
python modules/05-pubsub-streams/streams_orders.py consume c1     # terminal A
python modules/05-pubsub-streams/streams_orders.py consume c2     # terminal B: they split the work
python modules/05-pubsub-streams/streams_orders.py produce 5
python modules/05-pubsub-streams/streams_orders.py consume c3 --crash   # reads, never ACKs
python modules/05-pubsub-streams/streams_orders.py pending        # c3's entries stuck in the PEL
python modules/05-pubsub-streams/streams_orders.py reclaim c1     # XAUTOCLAIM takes them over
```

| | Pub/Sub | Streams | Kafka |
|---|---|---|---|
| Stored? | no | yes, in memory (trim with MAXLEN) | yes, on disk |
| Offline consumer gets old messages? | no | yes | yes |
| Consumer groups / acks | no | yes (`XREADGROUP`, `XACK`, PEL) | yes (offsets) |
| Ordering | per channel | per stream | per partition |
| Scale | fan-out to connected clients | one stream on one node | partitions across brokers |
| Use for | live notifications, invalidation broadcast | job queues, event logs at modest scale | high-volume event streaming |
