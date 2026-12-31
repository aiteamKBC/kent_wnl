"""
Checkout payloads (spec §9.9, §11). Error messages are localized by ``?lang=``.
The client's prices are never read: unit prices come from the catalog.
"""

from django.conf import settings
from django.utils import translation
from rest_framework import serializers

from apps.catalog.models import CrystalProduct, Product
from apps.catalog.serializers import pick_tile_images, product_image_payload
from apps.core.forms_api import msg as form_msg
from apps.leads.serializers import clean_phone, clean_utm

from .models import Order, PaymentMethod, ShippingZone

MAX_LINES = 20
MAX_QTY = 20

MESSAGES = {
    "product_unavailable": {
        "ar": "هذا المنتج غير متاح.",
        "en": "This product is not available.",
    },
    "not_purchasable": {
        "ar": "هذا المنتج غير متاح للشراء المباشر. يمكنكم طلب عرض سعر.",
        "en": "This product is not available for direct purchase. Please request a quote.",
    },
    "out_of_stock": {
        "ar": "«{name}» غير متوفر حاليًا.",
        "en": "“{name}” is out of stock.",
    },
    "not_enough_stock": {
        "ar": "المتوفر من «{name}» {count} فقط.",
        "en": "Only {count} of “{name}” left in stock.",
    },
    "invalid_governorate": {
        "ar": "يرجى اختيار محافظة صحيحة.",
        "en": "Please choose a valid governorate.",
    },
    "invalid_personalization": {
        "ar": "بيانات التخصيص غير صحيحة.",
        "en": "Invalid personalization details.",
    },
    "email_required_online": {
        "ar": "البريد الإلكتروني مطلوب للدفع الإلكتروني.",
        "en": "An email address is required to pay online.",
    },
    "payment_unavailable": {
        "ar": "الدفع الإلكتروني غير متاح حاليًا. يمكنكم اختيار الدفع عند الاستلام.",
        "en": "Online payment is currently unavailable. Please choose cash on delivery.",
    },
    "order_not_found": {
        "ar": "لم يتم العثور على الطلب.",
        "en": "Order not found.",
    },
    "retry_not_allowed": {
        "ar": "لا يمكن إعادة الدفع لهذا الطلب.",
        "en": "This order cannot be paid again.",
    },
    "cancel_not_allowed": {
        "ar": "لا يمكن إلغاء هذا الطلب الآن، فقد تم شحنه أو إلغاؤه. تواصلوا معنا لأي مساعدة.",
        "en": "This order can no longer be cancelled: it has shipped or was cancelled. "
        "Contact us for help.",
    },
}


def msg(code: str) -> str:
    lang = (translation.get_language() or settings.LANGUAGE_CODE)[:2]
    texts = MESSAGES[code]
    return texts.get(lang, texts["ar"])


def clean_personalization(value) -> dict:
    """A small flat object of short strings (e.g. line1, line2, style, base_finish)."""
    if value in (None, "", {}):
        return {}
    if not isinstance(value, dict) or len(value) > 16:
        raise serializers.ValidationError(msg("invalid_personalization"))
    cleaned = {}
    for key, item in value.items():
        if not isinstance(item, str | int | float | bool):
            raise serializers.ValidationError(msg("invalid_personalization"))
        cleaned[str(key)[:40]] = str(item).strip()[:200]
    return cleaned


# --------------------------------------------------------------------------- input


class OrderItemInputSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=["product", "crystal"], default="product")
    product = serializers.CharField(max_length=120)
    finish = serializers.CharField(
        max_length=120, required=False, allow_null=True, allow_blank=True
    )
    qty = serializers.IntegerField(min_value=1, max_value=MAX_QTY)
    personalization = serializers.JSONField(required=False)

    def validate_personalization(self, value):
        return clean_personalization(value)

    def validate(self, attrs):
        product = CrystalProduct.objects.filter(slug=attrs["product"], is_active=True).first() if attrs["kind"] == "crystal" else (
            Product.objects.active()
            .filter(collection__is_active=True, slug=attrs["product"])
            .select_related("default_finish", "product_type")
            .first()
        )
        if product is None:
            raise serializers.ValidationError({"product": msg("product_unavailable")})
        if isinstance(product, Product) and not (product.is_full_set or product.sold_individually):
            raise serializers.ValidationError({"product": msg("not_purchasable")})
        if not (product.is_purchasable and product.show_price and product.price_egp is not None):
            raise serializers.ValidationError({"product": msg("not_purchasable")})
        if product.track_stock and product.stock_quantity < attrs["qty"]:
            code = "not_enough_stock" if product.stock_quantity else "out_of_stock"
            raise serializers.ValidationError(
                {"qty": msg(code).format(name=product.name, count=product.stock_quantity)}
            )
        if isinstance(product, CrystalProduct):
            if attrs.get("finish"):
                raise serializers.ValidationError({"finish": form_msg("invalid_finish")})
            if attrs.get("personalization"):
                raise serializers.ValidationError({"personalization": msg("invalid_personalization")})
            return {**attrs, "product": product, "finish": None, "personalization": {}}
        finish_slug = (attrs.get("finish") or "").strip()
        if finish_slug:
            finish = product.finishes.filter(slug=finish_slug).first()
            if finish is None:
                raise serializers.ValidationError({"finish": form_msg("invalid_finish")})
        else:
            finish = product.default_finish
        personalization = attrs.get("personalization") or {}
        if personalization and not (product.can_personalize and personalization.get("line1")):
            raise serializers.ValidationError({"personalization": msg("invalid_personalization")})
        if personalization:
            from .engraving import validated_details
            try:
                personalization = validated_details(product, personalization, finish)
            except ValueError as error:
                raise serializers.ValidationError({"personalization": str(error)}) from error
        attrs["product"] = product
        attrs["finish"] = finish
        attrs["personalization"] = personalization
        return attrs


class OrderCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120)
    phone = serializers.CharField(max_length=30)
    email = serializers.EmailField(required=False, allow_blank=True)
    governorate = serializers.IntegerField()
    city = serializers.CharField(max_length=100)
    address_line1 = serializers.CharField(max_length=200)
    address_line2 = serializers.CharField(max_length=200, required=False, allow_blank=True)
    notes = serializers.CharField(max_length=1000, required=False, allow_blank=True)
    payment_method = serializers.ChoiceField(choices=PaymentMethod.choices)
    items = OrderItemInputSerializer(many=True, allow_empty=False, max_length=MAX_LINES)
    utm = serializers.JSONField(required=False)

    def validate_name(self, value):
        return value.strip()

    def validate_phone(self, value):
        return clean_phone(value)

    def validate_governorate(self, value):
        zone = ShippingZone.objects.filter(pk=value, is_active=True).first()
        if zone is None:
            raise serializers.ValidationError(msg("invalid_governorate"))
        return zone

    def validate_utm(self, value):
        return clean_utm(value)

    def validate(self, attrs):
        if attrs["payment_method"] == PaymentMethod.PAYMOB and not attrs.get("email"):
            raise serializers.ValidationError({"email": msg("email_required_online")})
        return attrs


# --------------------------------------------------------------------------- output


class ShippingZoneSerializer(serializers.ModelSerializer):
    class Meta:
        model = ShippingZone
        fields = ["id", "governorate", "fee_egp"]


def item_image_url(item) -> str | None:
    """The product's primary image (in the chosen finish when there is one)."""
    if item.crystal_id:
        return item.crystal.cover.url if item.crystal.cover else None
    product = item.product
    images = list(product.images.all())
    chosen = None
    if item.finish_id:
        in_finish = [i for i in images if i.finish_id == item.finish_id]
        chosen = next((i for i in in_finish if i.is_primary), None) or (
            in_finish[0] if in_finish else None
        )
    if chosen is None:
        chosen, _ = pick_tile_images(product)
    payload = product_image_payload(chosen, product) if chosen else None
    return payload["src"] if payload else None


class OrderItemStatusSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    product_slug = serializers.CharField(source="catalog_item.slug")
    name = serializers.CharField(source="catalog_item.name")
    kind = serializers.SerializerMethodField()
    collection_name = serializers.SerializerMethodField()
    finish_name = serializers.SerializerMethodField()
    qty = serializers.IntegerField()
    unit_price = serializers.DecimalField(max_digits=10, decimal_places=2)
    line_total = serializers.DecimalField(max_digits=12, decimal_places=2)
    personalization = serializers.SerializerMethodField()
    image = serializers.SerializerMethodField()

    def get_kind(self, obj):
        return "crystal" if obj.crystal_id else "product"

    def get_collection_name(self, obj):
        if obj.crystal_id:
            return "Crystal" if (translation.get_language() or "ar").startswith("en") else "الكريستال"
        return obj.product.collection.name

    def get_personalization(self, obj):
        # Only the engraved text: the rest (style, finish) is for the workshop.
        p = obj.personalization or {}
        return {"line1": p.get("line1", ""), "line2": p.get("line2", "")} if p else None

    def get_finish_name(self, obj):
        return obj.finish.name if obj.finish_id else None

    def get_image(self, obj):
        return item_image_url(obj)


class OrderStatusSerializer(serializers.ModelSerializer):
    has_review = serializers.SerializerMethodField()
    items = OrderItemStatusSerializer(many=True)
    # Shown on the result page; only the holder of the order's signed link can read it.
    delivery = serializers.SerializerMethodField()
    payment_review_required = serializers.SerializerMethodField()
    payment_retry_allowed = serializers.SerializerMethodField()
    cancellation = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = [
            "reference",
            "has_review",
            "payment_method",
            "payment_status",
            "fulfillment_status",
            "subtotal",
            "shipping_fee",
            "total",
            "currency",
            "created_at",
            "items",
            "delivery",
            "payment_review_required",
            "payment_retry_allowed",
            "cancellation",
        ]

    def get_has_review(self, obj):
        return obj.reviews.filter(kind="ORDER").exists()

    def get_payment_review_required(self, obj):
        attempt = obj.payment_attempts.first()
        return bool(attempt and attempt.state in ("CREATING", "UNKNOWN", "REVIEW"))

    def get_payment_retry_allowed(self, obj):
        return (
            obj.payment_method == "PAYMOB"
            and obj.payment_status in ("PENDING", "FAILED")
            and obj.fulfillment_status != "CANCELLED"
            and not self.get_payment_review_required(obj)
        )

    def get_cancellation(self, obj):
        """Whether the customer may still cancel, on what terms, and any refund owed."""
        from .services import cancellation

        terms = cancellation(obj)
        refund_due = obj.refund_due
        return {
            "allowed": terms["allowed"],
            "free_until": terms["free_until"].isoformat(),
            "within_free_window": terms["within_free_window"],
            "fee_percent": float(terms["fee_percent"]),
            "fee": str(terms["fee"]),
            "refund": str(terms["refund"]),
            "cancelled_at": obj.cancelled_at.isoformat() if obj.cancelled_at else None,
            "cancelled_fee": str(obj.cancel_fee),
            "refund_due": str(refund_due) if refund_due is not None else None,
            "refunded_at": obj.refunded_at.isoformat() if obj.refunded_at else None,
        }

    def get_delivery(self, obj):
        address = ", ".join(part for part in (obj.address_line1, obj.address_line2) if part)
        return {
            "name": obj.name,
            "governorate": str(obj.governorate),
            "city": obj.city,
            "address": address,
        }
