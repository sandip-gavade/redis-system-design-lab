#!/usr/bin/env sh
# MODULE 06a — RDB vs AOF, hands on. Run from the repo root with the main stack up.
set -e
cli() { docker compose exec -T redis redis-cli "$@"; }

echo "== current persistence settings =="
cli CONFIG GET save            # RDB snapshot rules, e.g. "3600 1 300 100 60 10000"
cli CONFIG GET appendonly      # AOF on/off (we start it with --appendonly yes)
cli CONFIG GET appendfsync     # everysec (default) | always | no

echo "== write some data, force an RDB snapshot =="
cli SET persist:demo "hello"
cli BGSAVE                     # fork() + write dump.rdb in the background
sleep 1
cli LASTSAVE                   # unix time of the last successful snapshot

echo "== AOF files (multi-part AOF since Redis 7) =="
docker compose exec -T redis ls -la /data /data/appendonlydir

echo "== restart Redis: data comes back from AOF =="
docker compose restart redis
sleep 2
cli GET persist:demo

echo "== rewrite (compact) the AOF =="
cli BGREWRITEAOF
