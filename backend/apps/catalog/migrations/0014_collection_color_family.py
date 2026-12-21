from django.db import migrations, models


def link_trust(apps, schema_editor):
    Collection = apps.get_model("catalog", "Collection")
    Collection.objects.using(schema_editor.connection.alias).filter(
        slug__in=["trust", "silver", "trust-black", "trust-brown"]
    ).update(color_family="trust")


class Migration(migrations.Migration):
    dependencies = [("catalog", "0013_crystalproduct_care_ar_crystalproduct_care_en_and_more")]
    operations = [
        migrations.AddField(
            model_name="collection", name="color_family",
            field=models.SlugField(max_length=80, blank=True, default="", db_index=True),
        ),
        migrations.RunPython(link_trust, migrations.RunPython.noop),
    ]
