from django.test import TestCase
from apps.restaurants.models import Restaurant
from .models import MenuCategory, MenuItem
class MenuModelTests(TestCase):
    def test_item_belongs_to_restaurant_category(self):
        restaurant = Restaurant.objects.create(name="Test", slug="test", address="Pune", cuisine="Cafe", image_url="https://images.example/test.jpg")
        category = MenuCategory.objects.create(restaurant=restaurant, name="Mains")
        item = MenuItem.objects.create(category=category, name="Bowl", price="199.00")
        self.assertEqual(item.category.restaurant, restaurant)
