"""Allow inserts on older installations retaining the retired PDF column.

Keep all existing PDF references. Fresh databases do not have this column.
"""
from django.db import migrations


def set_legacy_default(apps, schema_editor):
    connection = schema_editor.connection
    if connection.vendor != "postgresql":
        return
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT column_default FROM information_schema.columns "
            "WHERE table_schema = current_schema() AND table_name = %s AND column_name = %s",
            ["catalog_product", "pdf"],
        )
        row = cursor.fetchone()
        if row is not None and row[0] is None:
            schema_editor.execute("ALTER TABLE catalog_product ALTER COLUMN pdf SET DEFAULT ''")


def remove_legacy_default(apps, schema_editor):
    connection = schema_editor.connection
    if connection.vendor != "postgresql":
        return
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT column_default FROM information_schema.columns "
            "WHERE table_schema = current_schema() AND table_name = %s AND column_name = %s",
            ["catalog_product", "pdf"],
        )
        row = cursor.fetchone()
        if row is not None and row[0] in ("''::character varying", "''::text"):
            schema_editor.execute("ALTER TABLE catalog_product ALTER COLUMN pdf DROP DEFAULT")


class Migration(migrations.Migration):
    dependencies = [("catalog", "0015_crystalproduct_model_3d")]
    operations = [migrations.RunPython(set_legacy_default, remove_legacy_default)]
