from types import SimpleNamespace

from django.test import SimpleTestCase
from django.utils import translation
from django.utils.translation import gettext_lazy as _

from apps.core.templatetags.kent_admin import kent_page_title


class AdminHeadingTests(SimpleTestCase):
    def test_review_column_labels_are_localized(self):
        from apps.reviews.admin import ReviewAdmin

        with translation.override("ar"):
            for method, expected in (
                ("stars_display", "التقييم"),
                ("reply_state", "الرد"),
                ("display_state", "الظهور"),
            ):
                self.assertEqual(str(getattr(ReviewAdmin, method).short_description), expected)

    def test_custom_heading_is_localized_without_parent_breadcrumb(self):
        context = {
            "cl": SimpleNamespace(
                model_admin=SimpleNamespace(kent_head_title=_("Customer reviews"))
            )
        }
        with translation.override("ar"):
            self.assertEqual(str(kent_page_title(context)), "آراء العملاء")
        with translation.override("en"):
            self.assertEqual(str(kent_page_title(context)), "Customer reviews")

    def test_navigation_label_is_used_for_changelist(self):
        context = {
            "cl": SimpleNamespace(
                model_admin=SimpleNamespace(),
                opts=SimpleNamespace(
                    app_label="auth", model_name="user", verbose_name_plural="Users"
                ),
            )
        }
        with translation.override("ar"):
            self.assertEqual(str(kent_page_title(context)), "الفريق والصلاحيات")

    def test_form_heading_keeps_action_and_object_context(self):
        self.assertEqual(kent_page_title({"title": "Change order KO-24"}), "Change order KO-24")
