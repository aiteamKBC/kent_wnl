from django.db import migrations, models

import apps.catalog.models


class Migration(migrations.Migration):
    dependencies = [("catalog", "0016_legacy_pdf_default")]
    operations = [
        migrations.AddField(
            model_name="product",
            name="engraving_template",
            field=models.CharField(
                "قالب النيم تاج للحفر",
                max_length=40,
                blank=True,
                default="",
                choices=apps.catalog.models.engraving_template_choices,
                help_text="اختاري القالب المطابق للطقم من ملف DXF. تُستخدم مقاساته الأصلية بالملليمتر في التصميم الكامل.",
            ),
        )
    ]
