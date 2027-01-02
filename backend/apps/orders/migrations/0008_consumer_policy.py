from django.db import migrations, models


def ensure_column(apps, schema_editor):
    order = apps.get_model("orders", "Order")
    connection = schema_editor.connection
    if connection.vendor != "postgresql":
        with connection.cursor() as cursor:
            columns = connection.introspection.get_table_description(cursor, order._meta.db_table)
        if any(column.name == "consumer_policy" for column in columns):
            return
        schema_editor.add_field(order, order._meta.get_field("consumer_policy"))
        return

    # Some deployments already have a required jsonb column outside migration history.
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT atttypid = 'jsonb'::regtype, attnotnull, atthasdef
            FROM pg_attribute
            WHERE attrelid = 'orders_order'::regclass
              AND attname = 'consumer_policy' AND NOT attisdropped
        """)
        column = cursor.fetchone()
    if column is None:
        schema_editor.add_field(order, order._meta.get_field("consumer_policy"))
    elif not all(column[:2]):
        raise RuntimeError("Expected orders_order.consumer_policy to be NOT NULL jsonb")
    elif not column[2]:
        schema_editor.execute(
            "ALTER TABLE orders_order ALTER COLUMN consumer_policy SET DEFAULT '{}'::jsonb"
        )


class Migration(migrations.Migration):
    dependencies = [("orders", "0007_engraving_dimensions")]
    operations = [
        migrations.SeparateDatabaseAndState(state_operations=[
            migrations.AddField(
                model_name="order",
                name="consumer_policy",
                field=models.JSONField("شروط حماية المستهلك وقت الطلب", default=dict, db_default={}, editable=False, blank=True),
            ),
        ]),
        # Never drop pre-existing policy history on rollback.
        migrations.RunPython(ensure_column, migrations.RunPython.noop),
    ]
