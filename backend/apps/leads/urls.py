from django.urls import path
from .purchase_requests import PurchaseRequestView

from . import views

app_name = "leads"

urlpatterns = [
    path("purchase-requests/", PurchaseRequestView.as_view(), name="purchase-request"),
    path("quote-previews/<int:pk>/", views.personalization_preview_download, name="preview-download"),
    path("request-files/<int:pk>/", views.attachment_download, name="attachment-download"),
    path("quotes/", views.QuoteCreateView.as_view(), name="quote-create"),
    path("contact/", views.ContactCreateView.as_view(), name="contact-create"),
]
