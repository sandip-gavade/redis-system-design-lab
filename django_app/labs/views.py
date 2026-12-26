from django.http import JsonResponse


def index(request):
    return JsonResponse(
        {
            "module_01_cache_aside": [
                "GET /products/1/slow/   (always hits the 'DB', ~1s)",
                "GET /products/1/        (cache-aside: 1s first time, ~1ms after)",
                "POST /products/1/update/ (writes DB, deletes cache key)",
            ],
            "module_02_rate_limit": ["GET /api/fixed/", "GET /api/sliding/"],
            "module_03_leaderboard": [
                "POST /leaderboard/score/ player=alice points=10",
                "GET /leaderboard/top/?n=10",
                "GET /leaderboard/rank/alice/",
            ],
        }
    )
