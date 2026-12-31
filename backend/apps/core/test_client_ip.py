from django.core.exceptions import SuspiciousOperation
from django.test import RequestFactory, SimpleTestCase, override_settings
from django_ratelimit.core import is_ratelimited

from .client_ip import litespeed_client_ip


class ClientIPTests(SimpleTestCase):
    def test_proxy_uses_last_address(self):
        request = RequestFactory().post("/", HTTP_X_FORWARDED_FOR="192.0.2.1, 203.0.113.2")
        self.assertEqual(litespeed_client_ip(request), "203.0.113.2")

    def test_non_proxy_ignores_forwarded_header(self):
        request = RequestFactory().post(
            "/", REMOTE_ADDR="192.0.2.2", HTTP_X_FORWARDED_FOR="203.0.113.1"
        )
        self.assertEqual(litespeed_client_ip(request), "192.0.2.2")

    def test_invalid_proxy_input_is_rejected(self):
        for value in ("", "192.0.2.1,", "invalid", "fe80::1%eth0"):
            with self.subTest(value=value), self.assertRaises(SuspiciousOperation):
                litespeed_client_ip(RequestFactory().post("/", HTTP_X_FORWARDED_FOR=value))

    @override_settings(
        RATELIMIT_IP_META_KEY="apps.core.client_ip.litespeed_client_ip",
        RATELIMIT_ENABLE=True,
        CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache",
                            "LOCATION": "client-ip-test"}},
    )
    def test_rate_limit_per_client(self):
        def limited(chain):
            request = RequestFactory().post("/", HTTP_X_FORWARDED_FOR=chain)
            return is_ratelimited(request, group="client-ip-test", key="ip",
                                  rate="1/h", method="POST", increment=True)

        self.assertFalse(limited("203.0.113.1"))
        self.assertTrue(limited("192.0.2.1, 203.0.113.1"))
        self.assertFalse(limited("203.0.113.2"))
