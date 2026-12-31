"""Consumer policy and authenticated after-sales requests; never moves money or stock."""
from datetime import timedelta
from io import BytesIO

from django.db import transaction
from django.utils import timezone
from django.utils.cache import add_never_cache_headers
from rest_framework import serializers
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from PIL import Image

POLICY_AR = '''يمكن طلب الاستبدال أو الاسترجاع خلال 15 يومًا من الاستلام الفعلي، وفق حالة المنتج والاستثناءات القانونية. يُرجى الاحتفاظ بالملصق والملحقات والتغليف؛ إزالة الملصق لا تسقط الحقوق القانونية، خصوصًا عند وجود عيب.
للمنتج المعيب أو غير المطابق حق الاستبدال أو الاسترجاع خلال 30 يومًا من الاستلام دون تكلفة إضافية، دون الإخلال بالضمان أو بحقوق أفضل للمستهلك. تُرد القيمة بذات طريقة الشراء خلال أسبوع من تقديم طلب العيب وفق القانون.
المنتجات المحفورة أو المصنوعة حسب مواصفات العميل والمطابقة لطلبه مستثناة من الإرجاع لمجرد تغيير الرأي؛ العيب أو خطأ التنفيذ يظل قابلًا للمراجعة والاستبدال أو الاسترجاع.
لا تُفرض نفقات على ممارسة حق الإرجاع القانوني خلال 14 يومًا. تمتد سياسة كنت للإرجاع العادي إلى اليوم الخامس عشر بالشروط نفسها. نتواصل لتنسيق استلام المنتج ورد المبلغ أو الاستبدال، دون انتقاص الحقوق القانونية.
المعاينة قبل الاستلام متاحة فقط عند تأكيدها للطلب مع شركة الشحن. تسجيل الطلب هنا لا يُعد موافقة نهائية أو تنفيذًا لرد المبلغ؛ يمكنك متابعة حالته من تفاصيل طلب الشراء.'''
POLICY_EN = '''Request an exchange or return within 15 days of actual delivery, subject to product condition and statutory exceptions. Please retain labels, accessories and packaging; removing a label does not waive statutory rights, especially for a defective item.
Defective or non-conforming goods may be exchanged or returned within 30 days of delivery at no extra cost, without limiting warranty or stronger statutory rights. Defect refunds use the original payment method within one week of the request as required by law.
Engraved or made-to-order goods matching your specifications are excluded from change-of-mind returns; defects and production errors remain eligible for review, exchange or refund.
Statutory returns within 14 days carry no extra charges. Kent extends ordinary returns to day 15 on the same terms. We arrange collection and refund or exchange without limiting statutory rights.
Inspection before acceptance is available only when confirmed for the order with the carrier. Submitting a request is not final approval or a completed refund. Track progress in your order details.'''

def current_policy():
    from .models import ConsumerPolicy
    policy = ConsumerPolicy.objects.first()
    return policy.snapshot() if policy else {'version': '2026-12-31', 'days': 15, 'inspection': False, 'body_ar': POLICY_AR, 'body_en': POLICY_EN}

class ProtectionPolicyView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    def get(self, request):
        response = Response(current_policy())
        add_never_cache_headers(response)
        return response

class ReturnInput(serializers.Serializer):
    item = serializers.IntegerField(min_value=1)
    quantity = serializers.IntegerField(min_value=1)
    kind = serializers.ChoiceField(choices=['RETURN', 'EXCHANGE'])
    reason = serializers.ChoiceField(choices=['CHANGE_MIND', 'DEFECT', 'WRONG_ITEM', 'WARRANTY'])
    description = serializers.CharField(max_length=2000, min_length=5)
    photo = serializers.ImageField(required=False)
    def validate_photo(self, photo):
        if photo.size > 2 * 1024 * 1024:
            raise serializers.ValidationError('الصورة يجب ألا تتجاوز 2 ميجابايت / Maximum 2 MB.')
        with Image.open(photo) as image:
            if image.width * image.height > 16_000_000:
                raise serializers.ValidationError('الصورة كبيرة جدًا / Image dimensions too large.')
            image.thumbnail((1600, 1600))
            clean = BytesIO()
            image.convert('RGB').save(clean, format='JPEG', quality=85)
        return clean.getvalue()

class ReturnRequestView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    def order(self, request, reference):
        from .services import read_token
        from .models import Order
        token = request.query_params.get('token') if request.method == 'GET' else request.data.get('token')
        if read_token(token) != reference:
            from rest_framework.exceptions import NotFound
            raise NotFound()
        from django.shortcuts import get_object_or_404
        return get_object_or_404(Order, reference=reference)

    def get(self, request, reference):
        order = self.order(request, reference)
        policy = order.consumer_policy or current_policy()
        until = order.delivered_at + timedelta(days=policy['days']) if order.delivered_at else None
        data = {'delivered_at': order.delivered_at, 'return_until': until, 'ordinary_expired': bool(until and timezone.now() > until), 'policy': policy, 'policy_saved': bool(order.consumer_policy),
                'requests': list(order.return_requests.values('id', 'item_id', 'quantity', 'kind', 'reason', 'status', 'customer_message', 'created_at'))}
        response = Response(data)
        add_never_cache_headers(response)
        return response

    def post(self, request, reference):
        from apps.core.forms_api import guard_form_post
        blocked = guard_form_post(request, 'consumer-returns', rate='20/h')
        if blocked is not None:
            return blocked
        from .models import Order, ReturnRequest
        from rest_framework.exceptions import ValidationError
        order = self.order(request, reference)
        form = ReturnInput(data=request.data)
        form.is_valid(raise_exception=True)
        data = form.validated_data
        with transaction.atomic():
            order = Order.objects.select_for_update().get(pk=order.pk)
            if order.fulfillment_status != 'DELIVERED':
                raise ValidationError({'detail': 'يمكن تقديم الطلب بعد الاستلام / Requests open after delivery.'})
            item = order.items.filter(pk=data['item']).first()
            if not item or data['quantity'] > item.qty:
                raise ValidationError({'detail': 'القطعة أو الكمية غير صحيحة / Invalid item or quantity.'})
            if order.return_requests.filter(item=item, status__in=['NEW', 'REVIEW', 'COLLECTION']).exists():
                raise ValidationError({'detail': 'يوجد طلب مفتوح لهذه القطعة / An open request already exists.'})
            # Unknown historical delivery dates and personalization go to manual
            # review; neither labels nor the ordinary deadline block defect claims.
            policy = order.consumer_policy or current_policy()
            if data['reason'] == 'CHANGE_MIND' and order.delivered_at and timezone.now() > order.delivered_at + timedelta(days=policy['days']):
                raise ValidationError({'detail': 'انتهت مهلة تغيير الرأي؛ يمكنك الإبلاغ عن عيب أو طلب ضمان / Ordinary return period ended; defect and warranty claims remain available.'})
            record = ReturnRequest.objects.create(order=order, item=item, quantity=data['quantity'], kind=data['kind'], reason=data['reason'], description=data['description'], photo=data.get('photo'))
        return Response({'id': record.pk, 'status': record.status}, status=201)
