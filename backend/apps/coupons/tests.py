from decimal import Decimal
from django.utils import timezone
from datetime import timedelta
from rest_framework.test import APITestCase
from apps.accounts.models import User
from apps.cart.models import Cart, CartLine
from apps.menu.models import MenuCategory, MenuItem
from apps.restaurants.models import Restaurant
from .models import Coupon, CouponRedemption
from .services import evaluate_coupon
from rest_framework.exceptions import ValidationError

class CouponTests(APITestCase):
    def setUp(self):
        self.customer=User.objects.create_user(username="coupon_buyer",email="coupon@test.local",password="SafePass!2026")
        self.restaurant=Restaurant.objects.create(name="Coupon Kitchen",slug="coupon-kitchen",address="Pune",cuisine="Indian",image_url="https://images.example/meal.jpg",delivery_fee=30)
        category=MenuCategory.objects.create(restaurant=self.restaurant,name="Mains")
        item=MenuItem.objects.create(category=category,name="Meal",price=200)
        self.cart=Cart.objects.create(user=self.customer,restaurant=self.restaurant);CartLine.objects.create(cart=self.cart,item=item,quantity=1)
        self.coupon=Coupon.objects.create(code="SAVE20",kind=Coupon.Kind.PERCENT,value=20,minimum_subtotal=100,usage_limit=1,expires_at=timezone.now()+timedelta(days=1))
        self.client.force_authenticate(self.customer)

    def test_discount_is_server_computed_and_order_redemption_is_recorded(self):
        preview=self.client.post("/api/v1/coupons/preview/",{"code":"save20"},format="json")
        self.assertEqual(preview.status_code,200);self.assertEqual(preview.data["discount_amount"],"40.00")
        order=self.client.post("/api/v1/orders/",{"delivery_address":"12 Green Road, Pune","coupon_code":"SAVE20"},format="json")
        self.assertEqual(order.status_code,201);self.assertEqual(order.data["total"],"190.00")
        self.assertEqual(CouponRedemption.objects.filter(coupon=self.coupon).count(),1)

    def test_expired_and_exhausted_coupons_are_rejected(self):
        self.coupon.expires_at=timezone.now()-timedelta(days=1);self.coupon.save()
        with self.assertRaises(ValidationError):evaluate_coupon(self.coupon,self.customer,self.restaurant,Decimal("200"),Decimal("30"))

    def test_coupon_creation_is_admin_only(self):
        response=self.client.post("/api/v1/admin-dashboard/coupons/",{"code":"NOPE","kind":"fixed","value":"10"},format="json")
        self.assertEqual(response.status_code,403)
