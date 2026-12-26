"""
MODULE 03 — Leaderboard with a sorted set (ZSET).

A ZSET keeps members ordered by score using a skip list + hash table:
    ZINCRBY   add points            O(log N)
    ZREVRANGE top N with scores     O(log N + N)
    ZREVRANK  my rank (0-based)     O(log N)
    ZSCORE    my score              O(1)

Doing this in SQL means ORDER BY score DESC on every read, or a rank query
that scans; that's why "leaderboard" is the textbook Redis interview answer.

Variations worth knowing:
    * Daily/weekly boards: one key per period (lb:2026-12-26) + EXPIRE,
      then ZUNIONSTORE to build the weekly board from 7 daily ones.
    * Ties: Redis orders equal scores lexicographically by member. To make
      "first to reach the score wins", encode time into the score.
    * Huge boards: shard by region/bucket, or only rank the top K exactly.

Try:
    curl -X POST -d "player=alice&points=50" localhost:8000/leaderboard/score/
    curl -X POST -d "player=bob&points=70"   localhost:8000/leaderboard/score/
    curl localhost:8000/leaderboard/top/?n=5
    curl localhost:8000/leaderboard/rank/alice/
"""
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from .redis_client import r

BOARD = "lb:global"


@csrf_exempt
def add_score(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST only"}, status=405)
    player = request.POST["player"]
    points = float(request.POST.get("points", 1))
    new_score = r.zincrby(BOARD, points, player)
    return JsonResponse({"player": player, "score": new_score})


def top(request):
    n = int(request.GET.get("n", 10))
    rows = r.zrevrange(BOARD, 0, n - 1, withscores=True)
    return JsonResponse({"top": [{"rank": i + 1, "player": p, "score": s} for i, (p, s) in enumerate(rows)]})


def rank(request, player: str):
    pos = r.zrevrank(BOARD, player)
    if pos is None:
        return JsonResponse({"error": "unknown player"}, status=404)
    # Also return the neighbours: "you are #7, here is who is just above/below".
    start = max(pos - 2, 0)
    around = r.zrevrange(BOARD, start, pos + 2, withscores=True)
    return JsonResponse(
        {
            "player": player,
            "rank": pos + 1,
            "score": r.zscore(BOARD, player),
            "around_you": [{"rank": start + i + 1, "player": p, "score": s} for i, (p, s) in enumerate(around)],
        }
    )
