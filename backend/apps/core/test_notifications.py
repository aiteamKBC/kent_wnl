import json

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase, override_settings

from apps.leads.models import ContactMessage

from .models import AdminEvent


@override_settings(LOCAL_PREVIEW_ADMIN=False)
class NotificationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(username="bell", password=None)
        self.client.force_login(self.user)

    def test_open_acknowledges_only_displayed_events_and_persists(self):
        first = ContactMessage.objects.create(name="A", message="Hello")
        data = self.client.get('/admin/notifications/').json()
        self.assertEqual(data['unread'], 1)
        ContactMessage.objects.create(name="B", message="New")
        result = self.client.post('/admin/notifications/', json.dumps({'through':data['through']}), content_type='application/json')
        self.assertEqual(result.json()['unread'], 1)
        first.refresh_from_db()
        self.assertEqual(first.status, 'NEW')
        self.client.post('/admin/notifications/', json.dumps({'through':result.json()['through']}), content_type='application/json')
        self.assertEqual(self.client.get('/admin/notifications/').json()['unread'], 0)
        other = get_user_model().objects.create_superuser(username="other", password=None)
        self.client.force_login(other)
        self.assertEqual(self.client.get('/admin/notifications/').json()['unread'], 2)

    def test_status_change_is_a_new_event_but_unchanged_save_is_not(self):
        msg = ContactMessage.objects.create(name="A", message="Hello")
        msg.save()
        self.assertEqual(AdminEvent.objects.count(), 1)
        msg.status = 'CONTACTED'
        msg.save()
        self.assertEqual(AdminEvent.objects.count(), 2)

    def test_staff_permissions_and_private_events(self):
        staff = get_user_model().objects.create_user(username='staff', is_staff=True)
        ContactMessage.objects.create(name='A', message='Hello')
        AdminEvent.objects.create(source='private', object_id='1',label_ar='Private',label_en='Private',url='/admin/',permission='leads.view_contactmessage',admin_only=True)
        self.client.force_login(staff)
        self.assertEqual(self.client.get('/admin/notifications/').json()['unread'], 0)
        staff.user_permissions.add(Permission.objects.get(codename='view_contactmessage'))
        self.assertEqual(self.client.get('/admin/notifications/').json()['unread'], 1)
        self.client.logout()
        self.assertEqual(self.client.get('/admin/notifications/').status_code,302)

    def test_invalid_cursor_rejected(self):
        result=self.client.post('/admin/notifications/', '{"through":"bad"}',content_type='application/json')
        self.assertEqual(result.status_code,400)
