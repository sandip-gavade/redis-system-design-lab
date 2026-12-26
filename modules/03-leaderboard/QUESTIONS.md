# 03 · Interview questions — leaderboard

### 1. Design a real-time leaderboard for a game with 10 million players.
**Model answer:** The core is a Redis sorted set: member is player ID, score is points. Score updates are `ZINCRBY`, top 100 is `ZREVRANGE`, and a player's rank is `ZREVRANK`, all O(log N), so 10 million members is fine on one node, using roughly 1 GB. Writes go to the database as the source of truth, either first or asynchronously through a queue, and Redis is rebuilt from the database if lost. Player names and avatars come from a hash or the main cache, looked up for the 100 IDs on the page with a pipeline.

### 2. Why not just use SQL with ORDER BY?
**Model answer:** Top-N with an index is OK, but "what is my rank" means counting how many rows have a higher score, which is a range scan that gets slow at millions of rows and under constant updates. Updating the index on every score change also adds write load. A sorted set keeps the ranking incrementally, so both rank and top-N are logarithmic and served from memory.

### 3. How do you do daily, weekly and all-time boards?
**Model answer:** One key per period: `lb:daily:2026-12-26`, `lb:weekly:2026-W52`, `lb:alltime`. Each score update increments all of them in one pipeline. Period keys get an `EXPIRE` so old ones clean themselves up. Alternatively, keep only daily keys and build the weekly board with `ZUNIONSTORE` on demand or on a schedule.

### 4. How do you break ties?
**Model answer:** Redis orders equal scores by member name, which is rarely what the business wants. To rank whoever reached the score first higher, I encode time into the score, for example `points * 10^10 + (MAX_TIMESTAMP - timestamp)`, keeping it within the 53-bit precision of a double. Or keep a secondary sort in the application when displaying ties.

### 5. What if one sorted set gets too big or too hot?
**Model answer:** A single key lives on one shard, so it can't be split by Redis Cluster. Options: shard by region or league so each board is smaller, which also matches how games present rankings; cache the top 100 result for a second, since everyone reads the same page; and for an exact global rank across shards, sum `ZCOUNT` of higher scores on each shard. Many products show exact top ranks and an approximate percentile for everyone else.
