from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse
from django_q.models import OrmQ
from django_q.signing import SignedPackage

from .models import QuoteRequest


@override_settings(Q_CLUSTER={"name": "kent", "orm": "default", "sync": True})
class QuoteQueueTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_confirmation_does_not_run_email_even_with_sync_enabled(self):
        with patch("apps.notifications.tasks.send_templated") as send:
            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.post(reverse("leads:quote-create"), {
                    "name": "Test Customer", "phone": "+201001234567",
                    "email": "test@example.com", "country": "EG",
                    "request_kind": "personalization", "privacy_consent": True,
                    "request_details": {"line1": "Test", "style": "tajawal"},
                }, content_type="application/json")
            self.assertEqual(response.status_code, 201, response.content)
            quote = QuoteRequest.objects.get(reference=response.json()["reference"])
            self.assertEqual(quote.request_details["style"], "tajawal")
            send.assert_not_called()
        tasks = [SignedPackage.loads(row.payload) for row in OrmQ.objects.all()]
        self.assertEqual(len(tasks), 2)
        self.assertEqual({task["func"] for task in tasks}, {
            "apps.notifications.tasks.send_quote_received",
            "apps.notifications.tasks.send_sales_new_quote",
        })
        for task in tasks:
            self.assertFalse(task["sync"])
            self.assertEqual(task["args"], (quote.pk,))
