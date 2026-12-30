from unittest.mock import patch

from django.contrib.auth.models import Permission, User
from django.core.files.base import ContentFile
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import QuoteAttachment, QuoteRequest


@override_settings(LOCAL_PREVIEW_ADMIN=False)
class PrivatePreviewTests(TestCase):
    def setUp(self):
        self.quote = QuoteRequest.objects.create(
            reference="TEST-PREVIEW", name="Customer", phone="01000000000", country="EG",
            personalization_preview="quotes/previews/example.png",
        )
        self.url = reverse("leads:preview-download", args=[self.quote.pk])
        self.staff = User.objects.create_user(username="preview-staff", is_staff=True)
        self.staff.user_permissions.add(Permission.objects.get(codename="view_quoterequest"))

    def test_anonymous_request_requires_staff_login(self):
        self.assertEqual(self.client.get(self.url).status_code, 302)

    def test_authorized_staff_can_stream_preview(self):
        self.client.force_login(self.staff)
        storage = QuoteRequest._meta.get_field("personalization_preview").storage
        with patch.object(storage, "open", return_value=ContentFile(b"preview bytes")):
            response = self.client.get(self.url)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(b"".join(response.streaming_content), b"preview bytes")
            self.assertEqual(response["Cache-Control"], "private, no-store")

    def test_confidential_preview_is_not_available_to_ordinary_staff(self):
        self.quote.confidential = True
        self.quote.save(update_fields=["confidential"])
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_saved_nameplate_attachment_is_downloaded_from_preview_button(self):
        self.quote.personalization_preview = ''
        self.quote.request_kind = 'personalization'
        self.quote.request_details = {'line1': 'Customer'}
        self.quote.save()
        QuoteAttachment.objects.create(quote=self.quote, file='quotes/files/preview.png', original_name='nameplate-preview.png')
        self.client.force_login(self.staff)
        storage = QuoteAttachment._meta.get_field('file').storage
        with patch.object(storage, 'open', return_value=ContentFile(b'full nameplate bytes')):
            response = self.client.get(self.url)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(b''.join(response.streaming_content), b'full nameplate bytes')
            self.assertEqual(response['Content-Type'], 'image/png')
            self.assertIn('-full-nameplate.png', response['Content-Disposition'])
        listing = self.client.get(reverse('admin:leads_quoterequest_changelist'))
        self.assertContains(listing, self.url)
        self.assertContains(listing, 'تنزيل PNG — صورة الطقم المخصصة')
        self.quote.confidential = True
        self.quote.save()
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_missing_preview_does_not_substitute_an_uploaded_logo(self):
        self.quote.personalization_preview = ''
        self.quote.save()
        QuoteAttachment.objects.create(quote=self.quote, file='quotes/files/logo.png', original_name='logo.png')
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(self.url).status_code, 404)

    def test_staff_without_quote_permission_is_denied(self):
        self.staff.user_permissions.clear()
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(self.url).status_code, 403)
