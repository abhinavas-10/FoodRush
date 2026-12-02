from rest_framework.test import APITestCase
from apps.accounts.models import User
from apps.cart.models import Cart, CartLine
from apps.menu.models import MenuCategory, MenuItem
from apps.restaurants.models import Restaurant
from .models import Order

class OrderApiTests(APITestCase):
    def test_online_checkout_is_postponed_without_consuming_cart(self):
        response = self.client.post("/api/v1/orders/", {"delivery_address": "12 Green Road, Pune", "payment_method": "online"}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("Coming Soon", str(response.data))
        self.assertFalse(Order.objects.exists())
        self.assertTrue(CartLine.objects.filter(cart__user=self.customer).exists())

    def setUp(self):
        self.customer = User.objects.create_user(username="buyer", email="buyer@example.test", password="SafePass!2026")
        self.other = User.objects.create_user(username="other", email="other@example.test", password="SafePass!2026")
        self.restaurant = Restaurant.objects.create(name="Test Kitchen", slug="test-kitchen", address="Pune", cuisine="Cafe", image_url="https://images.example/test.jpg", delivery_fee="30.00")
        category = MenuCategory.objects.create(restaurant=self.restaurant, name="Mains")
        self.item = MenuItem.objects.create(category=category, name="Bowl", price="125.00")
        cart = Cart.objects.create(user=self.customer, restaurant=self.restaurant)
        CartLine.objects.create(cart=cart, item=self.item, quantity=2)
        self.client.force_authenticate(self.customer)

    def test_checkout_snapshots_server_price_and_clears_cart(self):
        response = self.client.post("/api/v1/orders/", {"delivery_address": "12 Green Road, Pune", "total": "0.01", "payment_method": "cash_on_delivery"}, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["subtotal"], "250.00")
        self.assertEqual(response.data["delivery_fee"], "30.00")
        self.assertEqual(response.data["total"], "280.00")
        self.assertEqual(response.data["payment_method"], "cash_on_delivery")
        self.assertEqual(response.data["payment_status"], "pay_on_delivery")
        self.assertEqual(response.data["status_history"][0]["status"], Order.Status.PLACED)
        self.assertEqual(response.data["lines"][0]["unit_price"], "125.00")
        self.assertFalse(CartLine.objects.filter(cart__user=self.customer).exists())

    def test_checkout_rejects_oversell_and_does_not_consume_stock(self):
        self.item.stock_quantity=1;self.item.save(update_fields=["stock_quantity"])
        response=self.client.post("/api/v1/orders/",{"delivery_address":"12 Green Road, Pune"},format="json")
        self.assertEqual(response.status_code,400)
        self.item.refresh_from_db();self.assertEqual(self.item.stock_quantity,1)

    def test_checkout_rejects_combined_oversell_across_cart_lines(self):
        cart = Cart.objects.get(user=self.customer)
        CartLine.objects.create(cart=cart, item=self.item, quantity=2)
        self.item.stock_quantity = 3
        self.item.save(update_fields=["stock_quantity"])
        response = self.client.post("/api/v1/orders/", {"delivery_address": "12 Green Road, Pune"}, format="json")
        self.assertEqual(response.status_code, 400)
        self.item.refresh_from_db()
        self.assertEqual(self.item.stock_quantity, 3)
        self.assertEqual(cart.lines.count(), 2)
        self.assertFalse(Order.objects.exists())

    def test_checkout_decrements_combined_quantity_once(self):
        cart = Cart.objects.get(user=self.customer)
        CartLine.objects.create(cart=cart, item=self.item, quantity=1)
        self.item.stock_quantity = 3
        self.item.save(update_fields=["stock_quantity"])
        response = self.client.post("/api/v1/orders/", {"delivery_address": "12 Green Road, Pune"}, format="json")
        self.assertEqual(response.status_code, 201)
        self.item.refresh_from_db()
        self.assertEqual(self.item.stock_quantity, 0)
        self.assertFalse(self.item.is_available)

    def test_orders_are_private_to_the_customer(self):
        order = Order.objects.create(customer=self.customer, restaurant=self.restaurant, delivery_address="12 Green Road, Pune", subtotal=125, delivery_fee=30, total=155)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(f"/api/v1/orders/{order.id}/").status_code, 404)

    def test_empty_cart_cannot_checkout(self):
        CartLine.objects.all().delete()
        response = self.client.post("/api/v1/orders/", {"delivery_address": "12 Green Road, Pune"}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_customer_can_cancel_only_a_placed_order(self):
        order=Order.objects.create(customer=self.customer,restaurant=self.restaurant,delivery_address="12 Green Road, Pune",subtotal=125,delivery_fee=30,total=155)
        cancelled=self.client.post(f"/api/v1/orders/{order.id}/cancel/",format="json")
        self.assertEqual(cancelled.status_code,200)
        self.assertEqual(cancelled.data["status"],Order.Status.CANCELLED)
        denied=self.client.post(f"/api/v1/orders/{order.id}/cancel/",format="json")
        self.assertEqual(denied.status_code,400)
