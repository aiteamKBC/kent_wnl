from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("orders", "0004_order_cancel_fee_order_cancelled_at_and_more")]

    operations = [
        migrations.AlterField(
            model_name="order",
            name="fulfillment_status",
            field=models.CharField(
                choices=[("NEW", "New"), ("PROCESSING", "Processing"),
                         ("SHIPPED", "Shipped"), ("IN_TRANSIT", "Out for delivery"),
                         ("DELIVERED", "Delivered"), ("CANCELLED", "Cancelled")],
                db_index=True, default="NEW", max_length=12,
                verbose_name="fulfillment status",
            ),
        ),
    ]
