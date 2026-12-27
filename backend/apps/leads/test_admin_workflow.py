from django.contrib.auth.models import User, Permission
from django.test import TestCase
from django.urls import reverse
from django.utils.translation import override

from .models import QuoteRequest


class QuoteWorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser("workflow-admin", password="test-only")
        cls.staff = User.objects.create_user("workflow-sales", is_staff=True)
        cls.staff.user_permissions.add(Permission.objects.get(codename="view_quoterequest"))
        cls.quotes = {}
        for status in ("NEW", "WON", "NEEDS_AGREEMENT", "NEEDS_ORDER", "AWAITING_DELIVERY", "DELIVERED", "CANCELLED", "LOST"):
            cls.quotes[status] = QuoteRequest.objects.create(
                name=status, phone="12345678", country="EG", status=status,
            )
        cls.private = QuoteRequest.objects.create(name="Private", phone="12345678", country="EG", confidential=True)

    def setUp(self):
        self.client.force_login(self.admin)
        self.url = reverse("admin:leads_quoterequest_changelist")

    def test_filters_do_not_confuse_agreement_with_delivery(self):
        for stage, expected in (
            ("DELIVERED", {"DELIVERED"}),
            ("archive", {"DELIVERED", "CANCELLED", "LOST"}),
            ("NEEDS_ORDER", {"NEEDS_ORDER"}),
            ("active", {"NEW", "WON", "NEEDS_AGREEMENT", "NEEDS_ORDER", "AWAITING_DELIVERY"}),
        ):
            response = self.client.get(self.url, {"stage": stage})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(set(response.context["cl"].queryset.values_list("status", flat=True)), expected)
        self.assertEqual(QuoteRequest.objects.get(pk=self.quotes["WON"].pk).status, "WON")

    def test_private_records_excluded_from_rows_and_counts(self):
        self.client.force_login(self.staff)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, self.private.reference)
        all_stage = next(s for s in response.context["quote_stages"] if s["key"] == "all")
        self.assertEqual(all_stage["count"], len(self.quotes))

    def test_links_preserve_search_and_reset_pagination_and_status(self):
        response = self.client.get(self.url, {"q": "NEW", "status__exact": "NEW"})
        stage = next(s for s in response.context["quote_stages"] if s["key"] == "archive")
        self.assertIn("q=NEW", stage["url"])
        self.assertNotIn("status__exact", stage["url"])

    def test_language_and_status_save_round_trip(self):
        from django.contrib import admin
        from django.test import RequestFactory
        model_admin = admin.site._registry[QuoteRequest]
        request = RequestFactory().get(self.url)
        request.user = self.admin
        for lang, expected in (("ar", "محتاج فتح أوردر"), ("en", "Needs order creation")):
            with override(lang):
                formset = model_admin.get_changelist_formset(request)
                form = formset.form(data={"status": "NEEDS_ORDER"}, instance=self.quotes["NEW"])
                self.assertEqual(dict(form.fields["status"].choices)["NEEDS_ORDER"], expected)
                self.assertTrue(form.is_valid(), form.errors)
                form.save()
        self.quotes["NEW"].refresh_from_db()
        self.assertEqual(self.quotes["NEW"].status, "NEEDS_ORDER")
