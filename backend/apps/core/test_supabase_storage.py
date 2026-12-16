from unittest.mock import Mock, patch

from django.core.exceptions import SuspiciousFileOperation
from django.core.files.base import ContentFile
from django.test import SimpleTestCase, override_settings

from .supabase_storage import SupabaseStorage


@override_settings(SUPABASE_URL="https://example.supabase.co", SUPABASE_SECRET_KEY="sb_secret_test")  # noqa: S106 - mock credential
class SupabaseStorageTests(SimpleTestCase):
    def setUp(self):
        self.public = SupabaseStorage("kent-public", public=True)
        self.private = SupabaseStorage("kent-private")

    def response(self, status=200, payload=None):
        response = Mock(status_code=status)
        response.json.return_value = payload or {}
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        return response

    def test_public_urls_encode_names_without_exposing_key(self):
        self.assertEqual(
            self.public.url("a folder/photo.webp"),
            "https://example.supabase.co/storage/v1/object/public/kent-public/a%20folder/photo.webp",
        )
        with self.assertRaises(ValueError):
            self.private.url("customer/logo.png")

    def test_unsafe_paths_are_rejected(self):
        for name in ("../secret", "/absolute", "a/../b", "a//b"):
            with self.subTest(name=name), self.assertRaises(SuspiciousFileOperation):
                self.public.url(name)

    @patch("apps.core.supabase_storage.requests.request")
    def test_missing_object_is_distinguished_from_permissions_failure(self, request):
        request.return_value = self.response(400, {"statusCode": "404", "code": "NoSuchKey"})
        self.assertFalse(self.public.exists("missing.webp"))
        request.return_value = self.response(403)
        with self.assertRaises(OSError):
            self.public.exists("blocked.webp")

    @patch("apps.core.supabase_storage.requests.request")
    def test_save_uses_binary_data_and_disallows_overwrite(self, request):
        request.return_value = self.response()
        content = ContentFile(b"file bytes")
        self.public._save("photo.webp", content)
        kwargs = request.call_args.kwargs
        self.assertEqual(kwargs["headers"]["Content-Type"], "image/webp")
        self.assertEqual(kwargs["headers"]["x-upsert"], "false")
        self.assertEqual(kwargs["headers"]["apikey"], "sb_secret_test")
        self.assertNotIn("Authorization", kwargs["headers"])
        self.assertIs(kwargs["data"], content)

    @patch("apps.core.supabase_storage.requests.request")
    def test_private_download_is_seekable_for_image_processing(self, request):
        response = self.response()
        response.iter_content.return_value = [b"abc", b"def"]
        request.return_value = response
        with self.private.open("customer/photo.jpg") as file:
            self.assertEqual(file.read(), b"abcdef")
            file.seek(0)
            self.assertEqual(file.read(3), b"abc")
        self.assertIn("/object/authenticated/kent-private/", request.call_args.args[1])

    @patch("apps.core.supabase_storage.requests.request")
    def test_info_uses_current_storage_response_fields(self, request):
        request.return_value = self.response(
            payload={"size": 42, "last_modified": "2026-12-15T11:00:00Z"}
        )
        self.assertEqual(self.public.size("photo.webp"), 42)
        self.assertEqual(self.public.get_modified_time("photo.webp").year, 2026)
