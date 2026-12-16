"""Public crystal inventory, independent from office sets and their components."""
from django.db.models import Prefetch
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.api import PublicReadMixin

from .models import CrystalImage, CrystalProduct


class CrystalListView(PublicReadMixin, APIView):
    cache_seconds = 0

    def get(self, request):
        products = CrystalProduct.objects.filter(is_active=True).prefetch_related(
            Prefetch("images", queryset=CrystalImage.objects.filter(is_visible=True))
        )
        return Response([
            {
                "slug": p.slug,
                "name": {"ar": p.name_ar, "en": p.name_en or p.name_ar},
                "description": {"ar": p.description_ar, "en": p.description_en or p.description_ar},
                "color": p.color,
                "price": float(p.price) if p.price is not None else None,
                "cover": p.cover.url if p.cover else "",
                "images": [i.image.url for i in p.images.all() if i.image],
                "featured": p.is_featured,
            }
            for p in products
        ])
