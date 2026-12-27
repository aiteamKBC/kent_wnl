"""Edit shared piece details from a set without creating a second price source."""
from django import forms
from django.db import transaction
from django.utils.translation import override

from .models import Product, SetComponent


class SetComponentForm(forms.ModelForm):
    piece_price = forms.DecimalField(label="سعر القطعة (ج.م.)", required=False, min_value=0, max_digits=12, decimal_places=2)
    piece_dimensions_ar = forms.CharField(label="المقاسات بالعربي", required=False, widget=forms.Textarea(attrs={"rows": 2}))
    piece_dimensions_en = forms.CharField(label="المقاسات بالإنجليزي", required=False, widget=forms.Textarea(attrs={"rows": 2}))
    shared_fields = {
        "piece_price": "price_egp",
        "piece_dimensions_ar": "dimensions_ar",
        "piece_dimensions_en": "dimensions_en",
    }

    class Meta:
        model = SetComponent
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, target in self.shared_fields.items():
            self.fields[name].help_text = "التعديل يخص القطعة نفسها في كل الأطقم. اختيار قطعة جديدة ثم الحفظ يُظهر قيمها الحالية."
            if self.instance.pk and self.instance.piece_id:
                self.initial[name] = getattr(self.instance.piece, target)
                if name.startswith("piece_dimensions_") and not self.initial[name]:
                    with override("en" if name.endswith("_en") else "ar"):
                        self.fields[name].widget.attrs["placeholder"] = self.instance.piece.measurements_text()

    def save(self, commit=True):
        with transaction.atomic():
            instance = super().save(commit=commit)
            if commit and instance.piece_id:
                updates = {target: self.cleaned_data[name] for name, target in self.shared_fields.items()
                           if name in self.changed_data and not self.fields[name].disabled}
                if updates:
                    # Update only edited fields; preserve price visibility, purchasing,
                    # numeric measurements, stock and unrelated concurrent edits.
                    piece = Product.objects.get(pk=instance.piece_id)
                    for key, value in updates.items():
                        setattr(piece, key, value)
                    piece.save(update_fields=list(updates))
            return instance
