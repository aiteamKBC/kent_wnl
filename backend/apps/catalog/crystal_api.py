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
                "price": float(p.price) if p.price is not None and p.show_price else None,
                "show_price": p.show_price,
                "is_purchasable": p.is_purchasable,
                "in_stock": not p.track_stock or p.stock_quantity > 0,
                "stock_left": p.stock_quantity if p.track_stock else None,
                "dimensions": {"ar": p.dimensions_ar, "en": p.dimensions_en or p.dimensions_ar},
                "materials": {"ar": p.materials_ar, "en": p.materials_en or p.materials_ar},
                "care": {"ar": p.care_ar, "en": p.care_en or p.care_ar},
                "model_3d": p.model_3d.url if p.model_3d else None,
                "cover": p.cover.url if p.cover else "",
                "images": [i.image.url for i in p.images.all() if i.image],
                "featured": p.is_featured,
                "seo": {
                    "title": {"ar": p.seo_title_ar or p.name_ar, "en": p.seo_title_en or p.name_en or p.name_ar},
                    "description": {"ar": p.seo_description_ar or p.description_ar, "en": p.seo_description_en or p.description_en or p.description_ar},
                },
            }
            for p in products
        ])
