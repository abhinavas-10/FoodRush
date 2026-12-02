from rest_framework.test import APITestCase
from apps.accounts.models import User
from .models import Notification

class NotificationPermissionTests(APITestCase):
    def setUp(self):
        self.user=User.objects.create_user(username="notice-user",email="notice@test.local",password="SafePass!2026")
        self.other=User.objects.create_user(username="notice-other",email="notice-other@test.local",password="SafePass!2026")
        self.notice=Notification.objects.create(user=self.user,kind="order.placed",title="Order placed",body="Order #1",link="/orders/1",dedupe_key="order:1:placed")
    def test_users_only_read_and_mark_their_own_notifications(self):
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.patch(f"/api/v1/notifications/{self.notice.pk}/",{"is_read":True},format="json").status_code,404)
        self.assertEqual(self.client.get("/api/v1/notifications/").data["count"],0)
        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.patch(f"/api/v1/notifications/{self.notice.pk}/",{"is_read":True},format="json").status_code,200)
        self.assertTrue(Notification.objects.get(pk=self.notice.pk).is_read)
    def test_preferences_validate_and_store_supported_boolean_flags(self):
        self.client.force_authenticate(self.user)
        path="/api/v1/notification-preferences/"
        self.assertEqual(self.client.patch(path,{"enabled_types":{"order.placed":False}},format="json").status_code,200)
        self.assertEqual(self.client.patch(path,{"enabled_types":{"unknown":False}},format="json").status_code,400)
