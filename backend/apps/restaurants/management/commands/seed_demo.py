from django.core.management.base import BaseCommand
from apps.restaurants.models import Restaurant
from apps.menu.models import MenuCategory, MenuItem
DATA = [
    ("Mango Tree Kitchen", "mango-tree-kitchen", "Indian", "Comforting regional plates with a bright twist.", "https://images.unsplash.com/photo-1603894584373-5ac82b2ae398?w=1200", "4.8", 25, [("House favourites", [("Paneer tikka bowl", "Smoky paneer, jeera rice and mint chutney", 289, True), ("Butter chicken", "Slow-cooked tomato gravy with basmati rice", 349, False)])]),
    ("Little Napoli", "little-napoli", "Italian", "Hand-stretched pizzas and pasta, made for sharing.", "https://images.unsplash.com/photo-1579751626657-72bc17010498?w=1200", "4.7", 30, [("Wood-fired", [("Margherita pizza", "San Marzano tomato, mozzarella, basil", 329, True), ("Truffle mushroom pasta", "Creamy parmesan and roasted mushrooms", 399, True)])]),
    ("Bun & Beyond", "bun-and-beyond", "Burgers", "Big, juicy burgers with a little extra crunch.", "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=1200", "4.6", 22, [("Signature burgers", [("Classic smash burger", "Double patty, cheddar, house sauce", 319, False), ("Crispy garden burger", "Chickpea patty, slaw and green chutney", 269, True)])]),
    ("Sora Sushi Bar", "sora-sushi-bar", "Japanese", "Fresh rolls, rice bowls and Japanese comfort food.", "https://images.unsplash.com/photo-1579871494447-9811cf80d66c?w=1200", "4.9", 35, [("Sushi & bowls", [("Avocado maki", "Six-piece roll with toasted sesame", 249, True), ("Salmon poke bowl", "Salmon, sushi rice, cucumber and edamame", 449, False)])]),
    ("The Dosa Room", "the-dosa-room", "South Indian", "Crisp dosas, slow sambar and strong filter coffee.", "https://images.unsplash.com/photo-1668236543090-82eba5ee5976?w=1200", "4.7", 20, [("Dosa classics", [("Masala dosa", "Golden dosa, potato masala and chutneys", 189, True), ("Ghee podi idli", "Soft idli with house podi and warm ghee", 159, True)])]),
    ("Greenhouse Salads", "greenhouse-salads", "Healthy", "Fresh bowls and thoughtful, feel-good lunches.", "https://images.unsplash.com/photo-1512621776951-a57141f2eefd?w=1200", "4.5", 28, [("Fresh bowls", [("Harvest grain bowl", "Quinoa, roasted vegetables, lemon tahini", 299, True), ("Avocado crunch salad", "Greens, avocado, seeds and citrus dressing", 329, True)])]),
]
class Command(BaseCommand):
    help = "Create or update local FoodRush demo restaurants and menus."
    def handle(self, *args, **options):
        for name, slug, cuisine, description, image, rating, minutes, groups in DATA:
            restaurant, _ = Restaurant.objects.update_or_create(slug=slug, defaults={"name": name, "cuisine": cuisine, "description": description, "address": "Indiranagar, Bengaluru", "image_url": image, "rating": rating, "delivery_minutes": minutes, "delivery_fee": 25, "is_published": True})
            for category_name, items in groups:
                category, _ = MenuCategory.objects.get_or_create(restaurant=restaurant, name=category_name)
                for item_name, desc, price, vegetarian in items:
                    MenuItem.objects.update_or_create(category=category, name=item_name, defaults={"description": desc, "price": price, "is_vegetarian": vegetarian, "image_url": image, "is_available": True})
        self.stdout.write(self.style.SUCCESS(f"Seeded {len(DATA)} restaurants and sample menus."))
