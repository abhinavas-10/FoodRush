from rest_framework.test import APITestCase
from apps.accounts.models import User
from apps.orders.models import Order
from apps.restaurants.models import Restaurant
from apps.menu.models import MenuCategory, MenuItem
from .models import Review

class ReviewPermissionTests(APITestCase):
    def test_anonymous_reply_is_rejected_before_review_lookup(self):
        response = self.client.post("/api/v1/reviews/1/reply/", {"body": "Unauthorized"}, format="json")
        self.assertEqual(response.status_code, 401)

    def setUp(self):
        self.customer=User.objects.create_user(username="reviewer",email="reviewer@test.local",password="SafePass!2026")
        self.other=User.objects.create_user(username="other",email="other@test.local",password="SafePass!2026")
        self.restaurant=Restaurant.objects.create(name="Reviewed",slug="reviewed",address="Pune",cuisine="Cafe",image_url="https://images.example/food.jpg")
        self.order=Order.objects.create(customer=self.customer,restaurant=self.restaurant,delivery_address="Main road, Pune",subtotal=100,delivery_fee=20,total=120,status=Order.Status.DELIVERED)
    def test_only_order_customer_can_review_and_only_once(self):
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.post("/api/v1/reviews/",{"order_id":self.order.id,"rating":5},format="json").status_code,404)
        self.client.force_authenticate(self.customer)
        first=self.client.post("/api/v1/reviews/",{"order_id":self.order.id,"rating":5,"body":"Lovely food"},format="json")
        self.assertEqual(first.status_code,201)
        second=self.client.post("/api/v1/reviews/",{"order_id":self.order.id,"rating":4},format="json")
        self.assertEqual(second.status_code,400)
        self.assertEqual(Review.objects.filter(order=self.order).count(),1)

    def test_review_item_must_be_in_delivered_order_and_owner_reply_is_scoped(self):
        category=MenuCategory.objects.create(restaurant=self.restaurant,name="Mains")
        item=MenuItem.objects.create(category=category,name="Soup",price=100)
        other_item=MenuItem.objects.create(category=category,name="Cake",price=100)
        from apps.orders.models import OrderLine
        OrderLine.objects.create(order=self.order,menu_item=item,item_name=item.name,quantity=1,unit_price=100)
        self.client.force_authenticate(self.customer)
        invalid=self.client.post("/api/v1/reviews/",{"order_id":self.order.id,"menu_item_id":other_item.id,"rating":5},format="json")
        self.assertEqual(invalid.status_code,400)
        valid=self.client.post("/api/v1/reviews/",{"order_id":self.order.id,"menu_item_id":item.id,"rating":5},format="json")
        self.assertEqual(valid.status_code,201)
        owner=User.objects.create_user(username="owner",email="review-owner@test.local",password="SafePass!2026",role=User.Role.OWNER)
        self.restaurant.owner=owner;self.restaurant.save(update_fields=["owner"])
        self.client.force_authenticate(owner)
        self.assertEqual(self.client.post(f"/api/v1/reviews/{valid.data['id']}/reply/",{"body":"Thanks for sharing."},format="json").status_code,200)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.post(f"/api/v1/reviews/{valid.data['id']}/reply/",{"body":"Unauthorized reply"},format="json").status_code,403)
