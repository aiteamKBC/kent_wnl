from django.contrib.admin.models import LogEntry
from django.contrib.auth.models import Permission, User
from django.test import TestCase
from django.urls import reverse

from apps.core.dashboard import _delivery

from .models import FulfillmentStatus as Status
from .models import Order, ShippingZone


class OrderWorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_superuser(
            "workflow", "workflow@example.com", "test-password"
        )
        cls.zone = ShippingZone.objects.create(governorate="Cairo", fee_egp=0)
        cls.orders = {}
        for status in Status:
            cls.orders[status] = Order.objects.create(
                name="Customer",
                phone="01000000000",
                governorate=cls.zone,
                city="Cairo",
                address_line1="Address",
                subtotal=100,
                shipping_fee=0,
                total=100,
                payment_method="COD",
                fulfillment_status=status,
            )
        cls.unpaid = Order.objects.create(
            name="Unpaid",
            phone="01000000000",
            governorate=cls.zone,
            city="Cairo",
            address_line1="Address",
            subtotal=100,
            shipping_fee=0,
            total=100,
            payment_method="PAYMOB",
            payment_status="PENDING",
        )
        cls.url = reverse("admin:orders_order_changelist")

    def setUp(self):
        self.client.force_login(self.user)

    def rows(self, query=None):
        response = self.client.get(self.url, query or {})
        self.assertEqual(response.status_code, 200)
        return response, set(response.context["cl"].queryset.values_list("pk", flat=True))

    def test_default_active_archive_cancelled_and_total(self):
        response, active = self.rows()
        self.assertEqual(len(active), 5)
        for stage, status in (("archive", Status.DELIVERED), ("cancelled", Status.CANCELLED)):
            _, rows = self.rows({"stage": stage})
            self.assertEqual(rows, {self.orders[status].pk})
        _, all_rows = self.rows({"stage": "all"})
        self.assertEqual(len(all_rows), 7)
        counts = {row["key"]: row["count"] for row in response.context["order_stages"]}
        self.assertEqual(counts["all"], counts["active"] + counts["archive"] + counts["cancelled"])

    def test_search_retains_global_counts_and_archive_details(self):
        delivered = self.orders[Status.DELIVERED]
        response, rows = self.rows({"stage": "archive", "q": delivered.reference})
        self.assertEqual(rows, {delivered.pk})
        self.assertEqual(
            next(x["count"] for x in response.context["order_stages"] if x["key"] == "all"), 7
        )
        self.assertEqual(
            self.client.get(reverse("admin:orders_order_change", args=[delivered.pk])).status_code,
            200,
        )

    def test_existing_dashboard_and_refund_links_still_work(self):
        _, rows = self.rows({"fulfillment_status__exact": Status.DELIVERED})
        self.assertEqual(rows, {self.orders[Status.DELIVERED].pk})
        cancelled = self.orders[Status.CANCELLED]
        cancelled.payment_status = "PAID"
        cancelled.payment_method = "PAYMOB"
        cancelled.save()
        _, rows = self.rows({"refund": "pending"})
        self.assertIn(cancelled.pk, rows)

    def act(self, action, ids):
        return self.client.post(
            self.url + "?stage=all", {"action": action, "_selected_action": ids, "index": "0"}
        )

    def test_full_sequence_archives_without_changing_money_or_stock(self):
        order = self.orders[Status.NEW]
        for action, state in (
            ("start_preparation", Status.PROCESSING),
            ("hand_to_delivery", Status.SHIPPED),
            ("out_for_delivery", Status.IN_TRANSIT),
            ("confirm_delivery", Status.DELIVERED),
        ):
            self.assertEqual(self.act(action, [order.pk]).status_code, 302)
            order.refresh_from_db()
            self.assertEqual(order.fulfillment_status, state)
        self.assertEqual(order.total, 100)
        self.assertEqual(order.payment_status, "PENDING")
        self.assertFalse(order.stock_reserved)
        self.assertEqual(LogEntry.objects.filter(object_id=str(order.pk)).count(), 4)
        self.assertNotIn(order.pk, self.rows()[1])
        self.assertIn(order.pk, self.rows({"stage": "archive"})[1])

    def test_unpaid_wrong_stage_and_cancelled_are_skipped(self):
        ids = [self.unpaid.pk, self.orders[Status.NEW].pk, self.orders[Status.CANCELLED].pk]
        self.act("confirm_delivery", ids)
        self.assertEqual(Order.objects.get(pk=ids[0]).fulfillment_status, Status.NEW)
        self.assertEqual(Order.objects.get(pk=ids[1]).fulfillment_status, Status.NEW)
        self.assertEqual(Order.objects.get(pk=ids[2]).fulfillment_status, Status.CANCELLED)
        self.assertFalse(LogEntry.objects.exists())

    def test_view_only_user_cannot_run_bulk_actions(self):
        viewer = User.objects.create_user("viewer", is_staff=True)
        viewer.user_permissions.add(Permission.objects.get(codename="view_order"))
        self.client.force_login(viewer)
        self.act("start_preparation", [self.orders[Status.NEW].pk])
        self.assertEqual(
            Order.objects.get(pk=self.orders[Status.NEW].pk).fulfillment_status, Status.NEW
        )

    def test_dashboard_totals_include_all_orders(self):
        summary = _delivery(self.user)
        self.assertEqual(summary["total"], 7)
        self.assertEqual(summary["delivered"], 1)
        self.assertIn("stage=archive", summary["archive_url"])
