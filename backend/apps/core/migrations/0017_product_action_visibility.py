from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [("core", "0016_sitesettings_announcement_active_and_more")]
    operations = [
        migrations.AddField(model_name="sitesettings", name="sets_show_model_3d", field=models.BooleanField(default=True, verbose_name="الأطقم — عرض 3D")),
        migrations.AddField(model_name="sitesettings", name="sets_show_buy", field=models.BooleanField(default=True, verbose_name="الأطقم — اشتر الآن")),
        migrations.AddField(model_name="sitesettings", name="sets_show_cart", field=models.BooleanField(default=True, verbose_name="الأطقم — إضافة إلى السلة")),
        migrations.AddField(model_name="sitesettings", name="sets_show_personalize", field=models.BooleanField(default=True, verbose_name="الأطقم — التخصيص")),
        migrations.AddField(model_name="sitesettings", name="pieces_show_model_3d", field=models.BooleanField(default=True, verbose_name="القطع — عرض 3D")),
        migrations.AddField(model_name="sitesettings", name="pieces_show_buy", field=models.BooleanField(default=True, verbose_name="القطع — اشتر الآن")),
        migrations.AddField(model_name="sitesettings", name="pieces_show_cart", field=models.BooleanField(default=True, verbose_name="القطع — إضافة إلى السلة")),
        migrations.AddField(model_name="sitesettings", name="pieces_show_personalize", field=models.BooleanField(default=True, verbose_name="القطع — التخصيص")),
        migrations.AddField(model_name="sitesettings", name="crystals_show_model_3d", field=models.BooleanField(default=True, verbose_name="الكريستالات — عرض 3D")),
        migrations.AddField(model_name="sitesettings", name="crystals_show_buy", field=models.BooleanField(default=True, verbose_name="الكريستالات — اشتر الآن")),
        migrations.AddField(model_name="sitesettings", name="crystals_show_cart", field=models.BooleanField(default=True, verbose_name="الكريستالات — إضافة إلى السلة")),
    ]
