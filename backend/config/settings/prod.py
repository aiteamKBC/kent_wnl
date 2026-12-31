"""Production settings (Hostinger VPS, Docker Compose, behind Nginx + TLS)."""

from .base import *  # noqa: F403
from .base import env

DEBUG = False

# Nginx terminates TLS and forwards the original scheme.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = True
SECURE_SSL_REDIRECT = env.bool("SECURE_SSL_REDIRECT", default=True)
SECURE_HSTS_SECONDS = env.int("SECURE_HSTS_SECONDS", default=60 * 60 * 24 * 365)
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
X_FRAME_OPTIONS = "DENY"

# kent-wnl uses one local LiteSpeed proxy. Other deployments can explicitly
# select HTTP_X_REAL_IP when their trusted proxy overwrites that header.
RATELIMIT_IP_META_KEY = env(
    "RATELIMIT_IP_META_KEY", default="apps.core.client_ip.litespeed_client_ip"
)

# Shared cache across Gunicorn workers (used by django-ratelimit) without Redis.
# Created by `python manage.py createcachetable` (run on deploy).
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.db.DatabaseCache",
        "LOCATION": "kent_cache",
    }
}
