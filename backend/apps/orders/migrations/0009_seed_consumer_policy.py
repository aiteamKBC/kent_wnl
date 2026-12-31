from django.db import migrations

def seed(apps, schema_editor):
    apps.get_model('orders', 'ConsumerPolicy').objects.get_or_create(pk=1)

class Migration(migrations.Migration):
    dependencies = [('orders', '0008_consumerpolicy_order_consumer_policy_and_more')]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
