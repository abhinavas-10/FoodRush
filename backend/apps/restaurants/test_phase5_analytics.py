from rest_framework.test import APITestCase
from apps.accounts.models import User
from apps.orders.models import Order
from apps.restaurants.models import Restaurant

class OwnerAnalyticsTests(APITestCase):
    def setUp(self):
        self.owner=User.objects.create_user(username="analytics_owner",email="analytics-owner@test.local",password="SafePass!2026",role=User.Role.OWNER)
        self.customer=User.objects.create_user(username="analytics_customer",email="analytics-customer@test.local",password="SafePass!2026")
        self.restaurant=Restaurant.objects.create(owner=self.owner,name="Metrics Kitchen",slug="metrics-kitchen",address="Pune",cuisine="Indian",image_url="https://images.example/meal.jpg")
        Order.objects.create(customer=self.customer,restaurant=self.restaurant,delivery_address="12 Green Road Pune",subtotal=200,delivery_fee=20,discount_amount=40,total=180,status=Order.Status.DELIVERED)
        self.client.force_authenticate(self.owner)

    def test_owner_analytics_uses_completed_records_and_has_csv_export(self):
        response=self.client.get("/api/v1/owner/analytics/")
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.data["completed_orders"],1)
        self.assertEqual(response.data["revenue"],"160.00")
        csv_response=self.client.get("/api/v1/owner/analytics/?format=csv")
        self.assertEqual(csv_response["Content-Type"],"text/csv")

    def test_owner_cannot_read_another_restaurants_analytics(self):
        other=User.objects.create_user(username="other_owner",email="other-owner@test.local",password="SafePass!2026",role=User.Role.OWNER)
        self.client.force_authenticate(other)
        response=self.client.get("/api/v1/owner/analytics/")
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.data["completed_orders"],0)
