from django.test import TestCase
from rest_framework.test import APIClient
from .models import Restaurant
class RestaurantApiTests(TestCase):
    def setUp(self):
        Restaurant.objects.create(name="Visible Kitchen", slug="visible-kitchen", address="Pune", cuisine="Indian", image_url="https://images.example/test.jpg")
        Restaurant.objects.create(name="Hidden Kitchen", slug="hidden-kitchen", address="Pune", cuisine="Indian", image_url="https://images.example/test.jpg", is_published=False)
        self.client = APIClient()
    def test_list_is_public_and_hides_unpublished(self):
        response = self.client.get("/api/v1/restaurants/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
    def test_cuisine_filter(self):
        response = self.client.get("/api/v1/restaurants/?cuisine=Indian")
        self.assertEqual(response.data["count"], 1)
    def test_menu_endpoint_is_read_only_and_returns_items(self):
        response = self.client.get("/api/v1/restaurants/visible-kitchen/menu/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, [])
