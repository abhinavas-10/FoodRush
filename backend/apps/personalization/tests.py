from rest_framework.test import APITestCase
from apps.accounts.models import User
from apps.menu.models import MenuCategory, MenuItem
from apps.orders.models import Order, OrderLine
from apps.restaurants.models import Restaurant
from .models import CustomerPreference, FavoriteRestaurant
from .services import recommend_items, similar_items

class PersonalizationTests(APITestCase):
    def setUp(self):
        self.customer=User.objects.create_user(username="taste",email="taste@test.local",password="SafePass!2026")
        self.restaurant=Restaurant.objects.create(name="Demo Curry",slug="demo-curry",address="Pune",cuisine="Indian",image_url="https://images.example/curry.jpg")
        category=MenuCategory.objects.create(restaurant=self.restaurant,name="Rice")
        self.biryani=MenuItem.objects.create(category=category,name="Chicken Biryani",description="Spiced basmati rice",price=180,is_available=True)
        self.paneer=MenuItem.objects.create(category=category,name="Paneer Rice Bowl",description="Vegetarian spiced rice",price=160,is_vegetarian=True)

    def test_cold_start_returns_available_ranked_items(self):
        self.assertEqual(set(x.id for x in recommend_items(self.customer)),{self.biryani.id,self.paneer.id})

    def test_hidden_menu_stays_hidden_in_customer_features(self):
        self.client.force_authenticate(self.customer)
        url = "/api/v1/customer/favorites/"
        for kind, obj in (("item", self.paneer), ("restaurant", self.restaurant)):
            self.assertEqual(self.client.post(url, {"kind": kind, "id": obj.pk}).status_code, 201)
        for published, suspended in ((False, False), (True, True)):
            self.restaurant.is_published = published
            self.restaurant.is_suspended = suspended
            self.restaurant.save()
            self.assertEqual(self.client.get(url).data, {"restaurants": [], "items": []})
            self.assertEqual(self.client.post(url, {"kind": "item", "id": self.paneer.pk}).status_code, 404)
            self.assertEqual(self.client.post("/api/v1/customer/viewed-items/", {"item_id": self.paneer.pk}).status_code, 400)
            self.assertEqual(self.client.get(f"/api/v1/menu-items/{self.paneer.pk}/similar/").status_code, 404)
            self.assertEqual(self.client.get("/api/v1/recommendations/?section=budget_friendly").data, [])

    def test_order_history_informs_preference_and_removes_purchased_item(self):
        order=Order.objects.create(customer=self.customer,restaurant=self.restaurant,delivery_address="Test address in Pune",subtotal=180,delivery_fee=0,total=180,status=Order.Status.DELIVERED)
        OrderLine.objects.create(order=order,menu_item=self.biryani,item_name=self.biryani.name,quantity=2,unit_price=180)
        rows=recommend_items(self.customer)
        self.assertNotIn(self.biryani.id,[x.id for x in rows])
        self.assertIn(self.paneer.id,[x.id for x in rows])

    def test_similarity_and_preference_api_are_customer_scoped(self):
        self.assertIn(self.paneer,similar_items(self.biryani))
        self.client.force_authenticate(self.customer)
        response=self.client.patch("/api/v1/customer/preferences/",{"favorite_cuisines":["Indian"],"vegetarian":True},format="json")
        self.assertEqual(response.status_code,200)
        self.assertTrue(CustomerPreference.objects.get(user=self.customer).vegetarian)
        self.client.post("/api/v1/customer/favorites/",{"kind":"restaurant","id":self.restaurant.id},format="json")
        self.assertEqual(FavoriteRestaurant.objects.filter(user=self.customer).count(),1)
        other=User.objects.create_user(username="other_taste",email="other-taste@test.local",password="SafePass!2026")
        self.client.force_authenticate(other)
        self.assertEqual(self.client.get("/api/v1/customer/favorites/").data,{"restaurants":[],"items":[]})

    def test_search_supports_price_diet_and_typo_matching(self):
        self.client.force_authenticate(self.customer)
        response=self.client.get("/api/v1/search/?q=chikn%20biryani%20under%20200")
        self.assertEqual(response.status_code,200)
        self.assertEqual([x["id"] for x in response.data["items"]],[self.biryani.id])
        veg=self.client.get("/api/v1/search/?q=vegetarian%20rice")
        self.assertTrue(all(x["is_vegetarian"] for x in veg.data["items"]))

    def test_non_vegetarian_search_is_distinct_from_vegetarian(self):
        for term in ("non-vegetarian", "non veg"):
            result = self.client.get("/api/v1/search/", {"q": term + " rice"})
            self.assertEqual([item["id"] for item in result.data["items"]], [self.biryani.id])
