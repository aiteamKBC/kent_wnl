"""Run directly with the development dependencies. Uses only in-memory SQLite."""
import os
import sys
from pathlib import Path

import django

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.update(DJANGO_SETTINGS_MODULE="config.settings.dev", DATABASE_URL="sqlite:///:memory:",
                  DJANGO_SECRET_KEY="isolated-upgrade-check")
django.setup()

from django.db import connection
from django.db.migrations.executor import MigrationExecutor


def migrate(target):
    return MigrationExecutor(connection).migrate([("orders", target)]).apps


def verify(start):
    before = migrate(start)
    zone = before.get_model("orders", "ShippingZone").objects.create(governorate="Test")
    policy = {"version": "original", "days": 23}
    order = before.get_model("orders", "Order").objects.create(
        reference="TEST-001", governorate=zone, subtotal=10, shipping_fee=2, total=12,
        consumer_policy=policy, payment_method="COD",
    )
    after = migrate("0010_merge_consumer_policy")
    assert after.get_model("orders", "Order").objects.get(pk=order.pk).consumer_policy == policy
    assert after.get_model("orders", "ConsumerPolicy").objects.filter(pk=1).exists()
    assert not MigrationExecutor(connection).migration_plan([("orders", "0010_merge_consumer_policy")])
    print(start, "OK")


if __name__ == "__main__":
    if connection.vendor != "sqlite" or connection.settings_dict["NAME"] != ":memory:":
        raise RuntimeError("Requires a private in-memory database")
    for branch in ("0008_consumer_policy", "0009_seed_consumer_policy"):
        verify(branch)
        connection.connection.close()
        connection.connection = None
