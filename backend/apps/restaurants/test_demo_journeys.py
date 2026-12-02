from decimal import Decimal

from django.core.management import CommandError, call_command
from django.test import override_settings
from rest_framework.test import APIClient, APITestCase

from apps.accounts.management.commands.seed_dev_accounts import PASSWORD
from apps.menu.models import MenuItem
from apps.orders.models import Order
from apps.restaurants.management.commands.seed_demo import seed_catalog
from apps.restaurants.models import Restaurant
from apps.reviews.models import Review


@override_settings(
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
    CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "demo-journeys"}},
)
class DemoJourneyTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        # Test runners supply an isolated database. Exercise the content separately
        # from the management command's file guard.
        seed_catalog()

    def request(self, client, method, path, status, data=None):
        kwargs = {"data": data, "format": "json"} if data is not None else {}
        response = getattr(client, method)(f"/api/v1{path}", **kwargs)
        self.assertEqual(response.status_code, status, getattr(response, "data", None))
        return response.data if hasattr(response, "data") else None

    def login(self, email, role, password=PASSWORD):
        client = APIClient()
        body = self.request(client, "post", "/auth/login/", 200, {"email": email, "password": password})
        self.assertEqual(body["user"]["role"], role)
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {body['access']}")
        return client, body["user"]

    def test_seed_content_and_public_discovery(self):
        seed_catalog()
        self.assertEqual(Restaurant.objects.count(), 10)
        self.assertEqual(MenuItem.objects.count(), 120)
        self.assertEqual(Review.objects.count(), 10)
        self.assertEqual(Order.objects.count(), 10)
        with self.assertRaises(CommandError):
            call_command("seed_demo", confirm_disposable=True)

        result = self.request(self.client, "get", "/restaurants/?cuisine=Kerala", 200)
        self.assertEqual([row["slug"] for row in result["results"]], ["pepper-coast-kitchen"])
        self.assertEqual(result["results"][0]["opening_hours"]["mon"]["open"], "08:00")
        north_indian = self.request(self.client, "get", "/restaurants/?cuisine=North%20Indian", 200)
        self.assertEqual([row["slug"] for row in north_indian["results"]], ["ember-and-tandoor"])
        menu = self.request(self.client, "get", "/restaurants/mango-tree-kitchen/", 200)["menu"]
        self.assertEqual(len(menu), 11)
        self.assertTrue(any(dish["option_groups"] for dish in menu))
        self.assertTrue(all(dish["image_url"] for dish in menu))
        search = self.request(self.client, "get", "/search/?q=Paneer%20tikka", 200)
        self.assertTrue(any(item["name"] == "Paneer tikka" for item in search["items"]))
        recommendations = self.request(self.client, "get", "/recommendations/", 200)
        self.assertTrue(recommendations["trending_near_you"])

    def test_customer_owner_partner_and_admin_complete_an_order(self):
        email, password = "integration-buyer@foodrush.test", "QA-journey!276"
        registered = self.request(self.client, "post", "/auth/register/", 201, {
            "username": "integration-buyer", "email": email, "password": password,
        })
        self.assertEqual(registered["user"]["role"], "customer")
        customer, buyer = self.login(email, "customer", password)
        owner, _ = self.login("owner@foodrush.test", "restaurant_owner")
        partner, _ = self.login("partner@foodrush.test", "delivery_partner")
        admin, _ = self.login("admin@foodrush.test", "admin")

        detail = self.request(customer, "get", "/restaurants/mango-tree-kitchen/", 200)
        restaurant_id = detail["id"]
        self.request(customer, "post", "/customer/favorites/", 201, {"kind": "restaurant", "id": restaurant_id})
        favorites = self.request(customer, "get", "/customer/favorites/", 200)
        self.assertEqual(favorites["restaurants"][0]["restaurant_id"], restaurant_id)

        dish = next(row for row in detail["menu"] if row["name"] == "Paneer tikka")
        large = next(option for option in dish["option_groups"][0]["options"] if option["name"] == "Large")
        self.request(customer, "post", "/cart/items/", 400, {"item_id": dish["id"], "quantity": 1})
        cart = self.request(customer, "post", "/cart/items/", 201, {
            "item_id": dish["id"], "quantity": 1, "selected_options": [large["id"]],
        })
        line = cart["lines"][0]
        self.assertEqual(Decimal(line["unit_price"]), Decimal("284.00"))
        cart = self.request(customer, "patch", f"/cart/items/{line['id']}/", 200, {"quantity": 2})
        self.assertEqual(Decimal(cart["subtotal"]), Decimal("568.00"))
        order = self.request(customer, "post", "/orders/", 201, {
            "delivery_address": "[QA] 75 Sample Street, Bengaluru",
            "payment_method": "cash_on_delivery",
        })
        order_id = order["id"]
        self.assertEqual(Decimal(order["total"]), Decimal("588.00"))
        self.assertFalse(self.request(customer, "get", "/cart/", 200)["lines"])
        self.request(partner, "get", f"/orders/{order_id}/", 403)

        self.request(owner, "patch", f"/owner/restaurants/{restaurant_id}/", 200, {"is_open": True})
        chapters = self.request(owner, "get", f"/owner/restaurants/{restaurant_id}/categories/", 200)
        self.request(owner, "post", "/owner/menu-items/", 201, {
            "category_id": chapters[0]["id"], "name": "QA lunch special", "price": "150.00",
        })
        self.assertIn(order_id, [row["id"] for row in self.request(owner, "get", "/owner/orders/", 200)])
        for action, expected in (("accept", "accepted"), ("prepare", "preparing"), ("ready", "ready_for_pickup")):
            changed = self.request(owner, "post", f"/owner/orders/{order_id}/transition/", 200, {"action": action})
            self.assertEqual(changed["status"], expected)

        jobs = self.request(partner, "get", "/partner/assignments/", 200)["assignments"]
        assignment_id = next(job["id"] for job in jobs if job["order_id"] == order_id)
        for action, expected in (("accept", "ready_for_pickup"), ("pickup", "picked_up"),
                                 ("out_for_delivery", "out_for_delivery"), ("delivered", "delivered")):
            changed = self.request(partner, "post", f"/partner/assignments/{assignment_id}/action/", 200, {"action": action})
            self.assertEqual(changed["order_status"], expected)
        self.assertIn(order_id, [row["id"] for row in self.request(customer, "get", "/orders/", 200)])
        tracked = self.request(customer, "get", f"/orders/{order_id}/", 200)
        self.assertEqual(tracked["status_history"][-1]["status"], "delivered")

        self.request(customer, "get", "/admin-dashboard/summary/", 403)
        self.request(admin, "get", "/admin-dashboard/users/?search=integration-buyer", 200)
        self.request(admin, "patch", f"/admin-dashboard/users/{buyer['id']}/", 200, {"is_active": True})
        self.request(admin, "get", "/admin-dashboard/restaurants/", 200)
        self.request(admin, "patch", f"/admin-dashboard/restaurants/{restaurant_id}/", 200, {"is_published": True})
        self.assertIn(order_id, [row["id"] for row in self.request(admin, "get", "/admin-dashboard/orders/", 200)["results"]])
        summary = self.request(admin, "get", "/admin-dashboard/summary/", 200)
        self.assertEqual(summary["delivered_orders"], 11)
        self.assertGreater(Decimal(summary["gross_merchandise_value"]), Decimal("568.00"))
