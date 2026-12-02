from rest_framework.test import APITestCase
from apps.accounts.models import User
from apps.orders.models import Order
from apps.restaurants.models import Restaurant

class AdminAnalyticsPermissionTests(APITestCase):
    def setUp(self):
        self.admin=User.objects.create_user(username="admin",email="admin@test.local",password="SafePass!2026",role=User.Role.ADMIN)
        self.customer=User.objects.create_user(username="buyer",email="buyer@test.local",password="SafePass!2026")
        self.restaurant=Restaurant.objects.create(name="Analytics Kitchen",slug="analytics-kitchen",address="Pune",cuisine="Cafe",image_url="https://images.example/food.jpg")
    def test_admin_summary_uses_database_counts_and_sales(self):
        Order.objects.create(customer=self.customer,restaurant=self.restaurant,delivery_address="Street, Pune",subtotal=300,delivery_fee=25,total=325,status=Order.Status.DELIVERED)
        self.client.force_authenticate(self.admin)
        response=self.client.get("/api/v1/admin-dashboard/summary/")
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.data["users"],2)
        self.assertEqual(response.data["orders"],1)
        self.assertEqual(response.data["gross_sales"],"300.00")
        self.assertEqual(response.data["platform_revenue"],"30.00")
    def test_non_admin_cannot_read_platform_analytics(self):
        self.client.force_authenticate(self.customer)
        self.assertEqual(self.client.get("/api/v1/admin-dashboard/summary/").status_code,403)
