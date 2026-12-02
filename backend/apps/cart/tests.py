from rest_framework.test import APITestCase
from apps.accounts.models import User
from apps.menu.models import MenuCategory, MenuItem, MenuOption, MenuOptionGroup
from apps.restaurants.models import Restaurant
from .models import Cart, CartLine

class CartApiTests(APITestCase):
    def setUp(self):
        self.customer = User.objects.create_user(username="buyer", email="buyer@example.test", password="SafePass!2026")
        self.other = User.objects.create_user(username="other", email="other@example.test", password="SafePass!2026")
        restaurant = Restaurant.objects.create(name="Test Kitchen", slug="test-kitchen", address="Pune", cuisine="Cafe", image_url="https://images.example/test.jpg", delivery_fee="30.00")
        category = MenuCategory.objects.create(restaurant=restaurant, name="Mains")
        self.item = MenuItem.objects.create(category=category, name="Bowl", price="100.00")
        group = MenuOptionGroup.objects.create(item=self.item, name="Extras", max_select=2)
        self.option = MenuOption.objects.create(group=group, name="Avocado", price_delta="25.00")
        self.client.force_authenticate(self.customer)

    def test_cart_uses_database_price_and_owner_scope(self):
        response = self.client.post("/api/v1/cart/items/", {"item_id": self.item.id, "quantity": 2, "selected_options": [self.option.id], "unit_price": "0.01"}, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["subtotal"], "250.00")
        line = CartLine.objects.get(cart__user=self.customer)
        self.assertEqual(line.item.price, 100)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.patch(f"/api/v1/cart/items/{line.id}/", {"quantity": 1}, format="json").status_code, 404)

    def test_non_customer_role_cannot_use_cart(self):
        owner = User.objects.create_user(username="owner", email="owner@example.test", password="SafePass!2026", role=User.Role.OWNER)
        self.client.force_authenticate(owner)
        self.assertEqual(self.client.get("/api/v1/cart/").status_code, 403)
