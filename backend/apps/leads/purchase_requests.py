"""Price-confirmation purchase requests: no payment, inventory reservation or invented price."""

from collections import Counter

from django.db import transaction
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.catalog.models import CrystalProduct, Finish, Product
from apps.core.forms_api import decoy_reference, guard_form_post, honeypot_triggered
from apps.notifications.tasks import queue_quote_emails

from .serializers import QuoteRequestCreateSerializer


class CheckoutDetails(serializers.Serializer):
    governorate = serializers.IntegerField(min_value=1)
    city = serializers.CharField(max_length=100)
    address_line1 = serializers.CharField(max_length=200)
    address_line2 = serializers.CharField(max_length=200, required=False, allow_blank=True)
    notes = serializers.CharField(max_length=1000, required=False, allow_blank=True)
    payment_method = serializers.ChoiceField(choices=['COD', 'PAYMOB'])

    def validate_governorate(self, value):
        from apps.orders.models import ShippingZone
        if not ShippingZone.objects.filter(pk=value, is_active=True).exists():
            raise serializers.ValidationError('يرجى اختيار محافظة صحيحة.')
        return value


class PurchaseItem(serializers.Serializer):
    product = serializers.SlugRelatedField(
        slug_field="slug", queryset=Product.objects.active().filter(collection__is_active=True),
        required=False,
    )
    crystal = serializers.SlugRelatedField(
        slug_field="slug", queryset=CrystalProduct.objects.filter(is_active=True), required=False,
    )
    finish = serializers.SlugRelatedField(
        slug_field="slug", queryset=Finish.objects.all(), required=False,
    )
    quantity = serializers.IntegerField(min_value=1, max_value=20)
    personalization = serializers.DictField(required=False)

    def validate(self, attrs):
        if bool(attrs.get("product")) == bool(attrs.get("crystal")):
            raise serializers.ValidationError("اختاري منتجًا واحدًا لكل سطر.")
        if attrs.get("crystal") and (attrs.get("personalization") or attrs.get("finish")):
            raise serializers.ValidationError("لون الكريستال محفوظ مع القطعة؛ التخصيص غير متاح لها.")
        return attrs


class PurchaseRequestView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        if refusal := guard_form_post(request, "quotes"):
            return refusal
        if honeypot_triggered(request):
            return Response({"reference": decoy_reference("KQ")}, status=status.HTTP_201_CREATED)
        if request.data.get("privacy_consent") is not True:
            raise serializers.ValidationError({"privacy_consent": "يرجى الموافقة على سياسة الخصوصية."})
        checkout = None
        if 'checkout' in request.data:
            delivery = CheckoutDetails(data=request.data['checkout'])
            delivery.is_valid(raise_exception=True)
            checkout = dict(delivery.validated_data)
            if checkout['payment_method'] == 'PAYMOB' and not request.data.get('email'):
                raise serializers.ValidationError({'email': 'البريد الإلكتروني مطلوب للدفع الإلكتروني.'})
            from apps.orders.models import ShippingZone
            checkout['governorate_name'] = str(ShippingZone.objects.get(pk=checkout['governorate']))
            checkout['payment_status'] = 'AWAITING_PRICE'
        items = serializers.ListField(child=PurchaseItem(), min_length=1, max_length=50)
        try:
            rows = items.run_validation(request.data.get("items"))
        except serializers.ValidationError as error:
            raise serializers.ValidationError({"items": error.detail}) from error
        quantities = Counter()
        prepared = []
        # Validate the entire basket before persisting any item or queuing notifications.
        for row in rows:
            product, crystal = row.get("product"), row.get("crystal")
            item = product or crystal
            key = ('product' if product else 'crystal', item.pk)
            quantities[key] += row['quantity']
            if item.track_stock and quantities[key] > item.stock_quantity:
                raise serializers.ValidationError({"items": f"الكمية المطلوبة غير متاحة: {item.name}"})
            details = {"intent": "purchase"}
            if personalization := row.get("personalization"):
                details = {**personalization, "intent": "purchase"}
            common = {key: request.data[key] for key in (
                "name", "phone", "email", "organization", "country", "message", "language", "utm", "page_url",
            ) if key in request.data}
            payload = {
                **common, "quantity": row["quantity"], "privacy_consent": True,
                "product": product.slug if product else None,
                "finish": row["finish"].slug if row.get("finish") else None,
                "request_kind": "personalization" if personalization else "quote",
                "request_details": details,
            }
            serializer = QuoteRequestCreateSerializer(data=payload)
            serializer.is_valid(raise_exception=True)
            if checkout:
                serializer.validated_data['request_details']['checkout'] = checkout
            if crystal:
                serializer.validated_data["request_details"].update({
                    "crystal": crystal.slug, "item_name": crystal.name, "color": crystal.color,
                })
            prepared.append(serializer)
        with transaction.atomic():
            quotes = [serializer.save(language=serializer.validated_data.get("language") or request.LANGUAGE_CODE)
                      for serializer in prepared]
            for quote in quotes:
                queue_quote_emails(quote)
        references = [quote.reference for quote in quotes]
        return Response({"request_only": True, "reference": references[0], "references": references}, status=status.HTTP_201_CREATED)
