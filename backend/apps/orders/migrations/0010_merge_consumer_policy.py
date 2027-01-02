from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("orders", "0008_consumer_policy"),
        ("orders", "0009_seed_consumer_policy"),
    ]
    # Both parents establish the same field. Joining their histories needs no DDL.
    operations = []
