"""One Redis client for the whole Django process (it holds a connection pool)."""
from django.conf import settings

from common import get_redis

r = get_redis(settings.REDIS_URL)
