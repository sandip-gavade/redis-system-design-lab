from django.urls import path

from labs import cache_aside, leaderboard, ratelimit, views

urlpatterns = [
    path("", views.index),
    # Module 01 — cache-aside
    path("products/<int:pid>/slow/", cache_aside.product_uncached),
    path("products/<int:pid>/", cache_aside.product_cached),
    path("products/<int:pid>/update/", cache_aside.product_update),
    # Module 02 — rate limiting
    path("api/fixed/", ratelimit.fixed_window_view),
    path("api/sliding/", ratelimit.sliding_window_view),
    # Module 03 — leaderboard
    path("leaderboard/score/", leaderboard.add_score),
    path("leaderboard/top/", leaderboard.top),
    path("leaderboard/rank/<str:player>/", leaderboard.rank),
]
