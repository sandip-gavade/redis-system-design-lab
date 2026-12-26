"""
Deliberately tiny Django settings: the lab is about Redis, not Django.
No database models are used, so SQLite is only here to keep Django happy.
"""
import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
# Make repo-root common.py importable from Django code.
sys.path.insert(0, str(BASE_DIR.parent))

SECRET_KEY = "lab-only-not-secret"
DEBUG = True
ALLOWED_HOSTS = ["*"]

INSTALLED_APPS = ["labs"]
MIDDLEWARE = ["django.middleware.common.CommonMiddleware"]
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}
}

REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
USE_TZ = True
