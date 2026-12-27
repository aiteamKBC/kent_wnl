from django.test import TestCase
from .models import SiteSettings
from .serializers import site_settings_payload

class ProductActionVisibilityTests(TestCase):
    def test_admin_switch_labels_follow_language(self):
        from django.contrib import admin
        from django.contrib.auth import get_user_model
        from django.test import RequestFactory

        user = get_user_model().objects.create_superuser('labels-admin', 'labels@example.com', 'test-password')
        request = RequestFactory().get('/admin/core/sitesettings/1/change/')
        request.user = user
        request.LANGUAGE_CODE = 'en'
        model_admin = admin.site._registry[SiteSettings]
        form = model_admin.get_form(request, SiteSettings.get_solo())
        self.assertEqual(form.base_fields['sets_show_cart'].label, 'Sets — Add to cart')
        self.assertEqual(model_admin.get_fieldsets(request)[0][0], 'Product buttons')
        request.LANGUAGE_CODE = 'ar'
        form = model_admin.get_form(request, SiteSettings.get_solo())
        self.assertNotEqual(form.base_fields['sets_show_cart'].label, 'Sets — Add to cart')

    def test_admin_autosave(self):
        from django.contrib.auth import get_user_model
        from django.urls import reverse
        from django.test import Client
        user = get_user_model().objects.create_superuser('switch-admin', 'admin@example.com', 'test-only-password')
        self.client.force_login(user)
        url = reverse('admin:core_sitesettings_product_actions')
        for group, actions in site_settings_payload(SiteSettings.get_solo())["product_actions"].items():
            for action in actions:
                for value in (False, True):
                    response = self.client.post(url, {'field': f'{group}_show_{action}', 'value': str(value).lower()})
                    self.assertEqual(response.status_code, 200)
                    public = self.client.get('/api/settings/')
                    self.assertEqual(public.json()['site']['product_actions'][group][action], value)
        self.assertEqual(self.client.post(url, {'field': 'company_name_ar', 'value': 'false'}).status_code, 400)
        self.assertEqual(self.client.get(url).status_code, 405)
        secure = Client(enforce_csrf_checks=True)
        secure.force_login(user)
        self.assertEqual(secure.post(url, {'field': 'sets_show_cart', 'value': 'false'}).status_code, 403)
        user.is_superuser = False
        user.save()
        self.assertEqual(self.client.post(url, {'field': 'sets_show_cart', 'value': 'false'}).status_code, 403)

    def test_each_switch_can_hide_and_restore_the_public_action(self):
        site = SiteSettings.get_solo()
        defaults = site_settings_payload(site)["product_actions"]
        for group, actions in defaults.items():
            for action in actions:
                field = f"{group}_show_{action}"
                for enabled in (False, True):
                    with self.subTest(group=group, action=action, enabled=enabled):
                        setattr(site, field, enabled)
                        site.save()
                        response = self.client.get("/api/settings/")
                        self.assertEqual(response.status_code, 200)
                        self.assertIn("no-store", response["Cache-Control"])
                        actual = response.json()["site"]["product_actions"]
                        self.assertEqual(actual[group][action], enabled)
                        for other_group, other_actions in defaults.items():
                            for other_action in other_actions:
                                if (other_group, other_action) != (group, action):
                                    self.assertTrue(actual[other_group][other_action])

    def test_defaults_preserve_all_existing_actions(self):
        actions = site_settings_payload(SiteSettings.get_solo())["product_actions"]
        self.assertEqual(set(actions), {"sets", "pieces", "crystals"})
        self.assertTrue(all(value for group in actions.values() for value in group.values()))
        self.assertNotIn("personalize", actions["crystals"])

    def test_switches_persist_independently_and_are_public(self):
        site = SiteSettings.get_solo()
        site.sets_show_cart = False
        site.pieces_show_model_3d = False
        site.crystals_show_buy = False
        site.save()
        site.refresh_from_db()
        actions = site_settings_payload(site)["product_actions"]
        self.assertFalse(actions["sets"]["cart"])
        self.assertTrue(actions["pieces"]["cart"])
        self.assertFalse(actions["pieces"]["model_3d"])
        self.assertTrue(actions["sets"]["model_3d"])
        self.assertFalse(actions["crystals"]["buy"])
        response = self.client.get("/api/settings/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["site"]["product_actions"], actions)
        self.assertNotIn("sales_email", response.json()["site"])
