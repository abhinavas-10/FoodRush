from rest_framework.test import APITestCase
from apps.accounts.models import User
from apps.menu.models import MenuCategory, MenuItem
from apps.orders.models import Order, OrderStatusHistory
from .models import Restaurant

class OwnerDashboardPermissionTests(APITestCase):
    def test_image_decoder_accepts_valid_png_and_rejects_invalid_file(self):
        from io import BytesIO
        from django.core.files.uploadedfile import SimpleUploadedFile
        from django.test import override_settings
        from PIL import Image

        png = BytesIO()
        Image.new("RGB", (8, 8)).save(png, "PNG")
        with override_settings(CLOUDINARY_CLOUD_NAME="", CLOUDINARY_API_KEY="", CLOUDINARY_API_SECRET=""):
            for data, expected in ((png.getvalue(), "Cloudinary is not configured"), (b"invalid", "not a valid supported image")):
                response = self.client.post("/api/v1/owner/images/", {
                    "image": SimpleUploadedFile("dish.png", data, content_type="image/png")
                }, format="multipart")
                self.assertEqual(response.status_code, 400)
                self.assertIn(expected, str(response.data["image"]))

    def setUp(self):
        self.owner=User.objects.create_user(username="owner",email="owner@test.local",password="SafePass!2026",role=User.Role.OWNER)
        self.other=User.objects.create_user(username="other-owner",email="other-owner@test.local",password="SafePass!2026",role=User.Role.OWNER)
        self.restaurant=Restaurant.objects.create(owner=self.owner,name="Owned Kitchen",slug="owned-kitchen",address="Pune",cuisine="Cafe",image_url="https://images.example/food.jpg")
        self.category=MenuCategory.objects.create(restaurant=self.restaurant,name="Mains")
        self.item=MenuItem.objects.create(category=self.category,name="Bowl",price=200)
        self.client.force_authenticate(self.owner)
    def test_owner_cannot_access_another_restaurant(self):
        other=Restaurant.objects.create(owner=self.other,name="Private Kitchen",slug="private-kitchen",address="Pune",cuisine="Cafe",image_url="https://images.example/food.jpg")
        self.assertEqual(self.client.patch(f"/api/v1/owner/restaurants/{other.id}/",{"name":"Hijacked"},format="json").status_code,404)

    def test_menu_prices_reject_nonfinite_and_out_of_precision_values(self):
        for price in ["NaN", "Infinity", "-Infinity", "1000000", "1.001"]:
            with self.subTest(price=price):
                response = self.client.post("/api/v1/owner/menu-items/", {"category_id": self.category.id, "name": "Invalid", "price": price}, format="json")
                self.assertEqual(response.status_code, 400, response.data)
                response = self.client.patch(f"/api/v1/owner/menu-items/{self.item.id}/", {"price": price}, format="json")
                self.assertEqual(response.status_code, 400, response.data)
                response = self.client.patch(f"/api/v1/owner/menu-items/{self.item.id}/", {"discount_price": price}, format="json")
                self.assertEqual(response.status_code, 400, response.data)
        self.assertEqual(MenuItem.objects.count(), 1)
        self.item.refresh_from_db()
        self.assertEqual(self.item.price, 200)

    def test_profile_update_preserves_local_demo_image(self):
        self.restaurant.image_url = "/images/editorial/butter-chicken.jpg"
        self.restaurant.save(update_fields=["image_url"])
        response = self.client.patch(f"/api/v1/owner/restaurants/{self.restaurant.id}/", {"is_open": False}, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        self.restaurant.refresh_from_db()
        self.assertFalse(self.restaurant.is_open)
        self.assertEqual(self.restaurant.image_url, "/images/editorial/butter-chicken.jpg")

    def test_invalid_profile_returns_validation_error_without_saving(self):
        for image in ["not-a-url", "/images/../secret.jpg", "//external.test/image.jpg"]:
            response = self.client.patch(f"/api/v1/owner/restaurants/{self.restaurant.id}/", {"image_url": image}, format="json")
            self.assertEqual(response.status_code, 400, response.data)
        response = self.client.patch(f"/api/v1/owner/restaurants/{self.restaurant.id}/", {"delivery_fee": "not-a-number"}, format="json")
        self.assertEqual(response.status_code, 400, response.data)
        self.restaurant.refresh_from_db()
        self.assertEqual(self.restaurant.image_url, "https://images.example/food.jpg")
    def test_owner_can_edit_profile_and_item_without_changing_other_records(self):
        response=self.client.patch(f"/api/v1/owner/restaurants/{self.restaurant.id}/",{"is_open":False,"opening_hours":{"mon":{"open":"09:00","close":"18:00","closed":False}}},format="json")
        self.assertEqual(response.status_code,200)
        self.restaurant.refresh_from_db(); self.assertFalse(self.restaurant.is_open)
        response=self.client.patch(f"/api/v1/owner/menu-items/{self.item.id}/",{"price":"250.00","discount_price":"220.00"},format="json")
        self.assertEqual(response.status_code,200)
        self.item.refresh_from_db(); self.assertEqual(self.item.effective_price,220)
    def test_invalid_owner_order_transition_is_rejected_and_logged_only_on_success(self):
        customer=User.objects.create_user(username="buyer",email="buyer@test.local",password="SafePass!2026")
        order=Order.objects.create(customer=customer,restaurant=self.restaurant,delivery_address="Street, Pune",subtotal=200,delivery_fee=25,total=225)
        invalid=self.client.post(f"/api/v1/owner/orders/{order.id}/transition/",{"action":"ready"},format="json")
        self.assertEqual(invalid.status_code,400)
        self.assertEqual(OrderStatusHistory.objects.filter(order=order).count(),0)
        accepted=self.client.post(f"/api/v1/owner/orders/{order.id}/transition/",{"action":"accept","estimated_prep_minutes":30},format="json")
        self.assertEqual(accepted.status_code,200)
        order.refresh_from_db(); self.assertEqual(order.status,Order.Status.ACCEPTED)
        self.assertEqual(OrderStatusHistory.objects.filter(order=order).count(),1)
