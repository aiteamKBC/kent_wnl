"""Read-only checkout deployment checks. Never creates a customer order."""

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.test import RequestFactory
from django.utils.module_loading import import_string


class Command(BaseCommand):
    help = "Verify the kent-wnl production proxy configuration and checkout database."

    def handle(self, **options):
        key = settings.RATELIMIT_IP_META_KEY
        if key != "apps.core.client_ip.litespeed_client_ip":
            raise CommandError("Unexpected rate limit configuration for kent-wnl")
        request = RequestFactory().get("/", HTTP_X_FORWARDED_FOR="192.0.2.1, 203.0.113.9")
        if import_string(key)(request) != "203.0.113.9":
            raise CommandError("Invalid proxy address selection")
        if connection.vendor != "postgresql":
            raise CommandError("Expected PostgreSQL")
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT atttypid = 'jsonb'::regtype AND attnotnull AND atthasdef
                FROM pg_attribute WHERE attrelid = 'orders_order'::regclass
                AND attname = 'consumer_policy' AND NOT attisdropped
            """)
            if cursor.fetchone() != (True,):
                raise CommandError("Check orders.0008 and the consumer_policy column")
            cache = settings.CACHES["default"]
            if cache["BACKEND"] == "django.core.cache.backends.db.DatabaseCache":
                cursor.execute("SELECT to_regclass(%s)", [cache["LOCATION"]])
                if cursor.fetchone()[0] is None:
                    raise CommandError("Missing cache table. Run createcachetable.")
        self.stdout.write(self.style.SUCCESS("Checkout configuration and schema OK"))
