from decimal import Decimal
from pathlib import Path

from django.apps import apps
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

from apps.accounts.management.commands.seed_dev_accounts import ACCOUNTS, PASSWORD
from apps.accounts.models import User
from apps.delivery.models import DeliveryPartnerProfile
from apps.menu.models import MenuCategory, MenuItem, MenuOption, MenuOptionGroup
from apps.orders.models import Order, OrderLine, OrderStatusHistory
from apps.restaurants.management.demo_catalog import CATALOG, DISH_PHOTOS
from apps.restaurants.management.demo_images import DISH_ASSETS, RESTAURANT_ASSETS, asset_url
from apps.restaurants.models import Restaurant
from apps.reviews.models import Review


DEMO_DATABASE = "foodrush-demo.sqlite3"
MARKER_TABLE = "foodrush_local_demo_marker"
DEMO_ADDRESS = "[DEMO] 12 Sample Lane, Bengaluru — no delivery"
MENU_ART = ("starter", "main", "side")
RATINGS = (5, 5, 4, 5, 5, 4, 5, 4, 5, 4)
DEMO_STEPS = (
    Order.Status.PLACED, Order.Status.ACCEPTED, Order.Status.PREPARING,
    Order.Status.READY_FOR_PICKUP, Order.Status.PICKED_UP,
    Order.Status.OUT_FOR_DELIVERY, Order.Status.DELIVERED,
)
WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


def opening_hours(cuisine):
    opens = "08:00" if cuisine in {"Kerala", "South Indian"} else "11:30"
    return {
        day: {
            "open": opens,
            "close": "22:30" if day in {"fri", "sat"} else "21:30",
            "closed": False,
        }
        for day in WEEKDAYS
    }


def photo_url(photo_id, width):
    return f"https://images.unsplash.com/photo-{photo_id}?auto=format&fit=crop&w={width}&q=82"


def verify_demo_database():
    database = Path(str(connection.settings_dict["NAME"])).resolve()
    if not settings.DEBUG or connection.vendor != "sqlite" or database != settings.BASE_DIR.resolve() / DEMO_DATABASE:
        raise CommandError(f"Use DEBUG=true and a dedicated local SQLite database named backend/{DEMO_DATABASE}.")
    application_models = [model for model in apps.get_models() if model.__module__.startswith("apps.")]
    tables = set(connection.introspection.table_names())
    if any(model._meta.db_table not in tables for model in application_models):
        raise CommandError("Apply the Django migrations to the isolated demo database before seeding.")
    if MARKER_TABLE in tables:
        with connection.cursor() as cursor:
            cursor.execute(f"SELECT purpose FROM {MARKER_TABLE} WHERE id = 1")
            if cursor.fetchone() != ("disposable FoodRush demo",):
                raise CommandError("Invalid demo database marker.")
        return

    # On first use, allow migrated schemas and Django's framework metadata only.
    for model in application_models:
        if model._base_manager.exists():
            raise CommandError(f"This database already contains {model._meta.label} data. Use a fresh demo database.")
    with connection.cursor() as cursor:
        cursor.execute(f"CREATE TABLE {MARKER_TABLE} (id integer PRIMARY KEY, purpose text NOT NULL)")
        cursor.execute(f"INSERT INTO {MARKER_TABLE} (id, purpose) VALUES (%s, %s)", [1, "disposable FoodRush demo"])


def seed_accounts():
    accounts = {}
    for username, email, role in ACCOUNTS:
        user = User.objects.filter(username=username, email=email, role=role).first()
        if user is None:
            if User.objects.filter(username=username).exists() or User.objects.filter(email=email).exists():
                raise CommandError(f"Seed identity {email} is already in use.")
            user = User.objects.create_user(
                username=username, email=email, role=role, password=PASSWORD,
                is_staff=role == User.Role.ADMIN, is_superuser=role == User.Role.ADMIN,
            )
        accounts[role] = user
    DeliveryPartnerProfile.objects.get_or_create(
        user=accounts[User.Role.PARTNER],
        defaults={"is_approved": True, "is_online": True, "vehicle_type": "Bicycle"},
    )
    return accounts


def seed_menu(restaurant, chapters):
    featured = []
    for chapter_index, (name, rows) in enumerate(chapters):
        category, _ = MenuCategory.objects.get_or_create(
            restaurant=restaurant, name=name, defaults={"sort_order": chapter_index}
        )
        for index, row in enumerate(rows.strip().splitlines()):
            name, price, dietary, description = row.split("|")
            photo = DISH_PHOTOS.get(name)
            item, _ = MenuItem.objects.get_or_create(
                category=category, name=name, defaults={
                    "description": description, "price": Decimal(price),
                    "is_vegetarian": dietary != "N",
                    "dietary_tags": ["vegan"] if dietary == "P" else [],
                    "image_url": asset_url(DISH_ASSETS[name]) if name in DISH_ASSETS else photo_url(photo, 720) if photo else f"/images/demo/{MENU_ART[chapter_index]}.svg",
                    "is_available": (chapter_index, index) != (2, 3),
                    "stock_quantity": 30 if index == 0 else None,
                },
            )
            if index == 0:
                group, _ = MenuOptionGroup.objects.get_or_create(
                    item=item, name="Serving size", defaults={"required": True, "min_select": 1}
                )
                regular, _ = MenuOption.objects.get_or_create(group=group, name="Regular")
                MenuOption.objects.get_or_create(group=group, name="Large", defaults={"price_delta": Decimal("65.00")})
                featured.append((item, regular))
    return featured


def seed_history(restaurant, customer, item, option, rating):
    order, created = Order.objects.get_or_create(
        restaurant=restaurant, customer=customer, delivery_address=DEMO_ADDRESS,
        defaults={
            "subtotal": item.effective_price, "delivery_fee": restaurant.delivery_fee,
            "total": item.effective_price + restaurant.delivery_fee, "status": Order.Status.DELIVERED,
        },
    )
    if created:
        OrderLine.objects.create(
            order=order, menu_item=item, item_name=item.name, quantity=1,
            unit_price=item.effective_price,
            options_snapshot=[{"id": option.pk, "name": option.name, "price_delta": "0.00"}],
        )
        OrderStatusHistory.objects.bulk_create([
            OrderStatusHistory(
                order=order, status=step, previous_status=DEMO_STEPS[index - 1] if index else "",
                note="Development-only demo history",
            )
            for index, step in enumerate(DEMO_STEPS)
        ])
    Review.objects.get_or_create(
        order=order,
        defaults={
            "customer": customer, "restaurant": restaurant, "menu_item": item, "rating": rating,
            "body": f"[DEMO REVIEW] The {item.name.lower()} arrived neatly packed and ready to serve.",
        },
    )


def seed_catalog():
    accounts = seed_accounts()
    for index, (name, slug, cuisine, area, minutes, photo, chapters) in enumerate(CATALOG):
        restaurant, _ = Restaurant.objects.get_or_create(
            slug=slug, defaults={
                "owner": accounts[User.Role.OWNER], "name": name, "cuisine": cuisine,
                "description": f"Fictional demo kitchen serving {cuisine} food in {area}.",
                "address": f"[DEMO] {area}, Bengaluru", "image_url": asset_url(RESTAURANT_ASSETS[slug]) if slug in RESTAURANT_ASSETS else photo_url(photo, 1000),
                "rating": RATINGS[index], "delivery_minutes": minutes,
                "delivery_fee": Decimal(20 + (index % 5) * 5),
                "latitude": Decimal("12.9784"), "longitude": Decimal("77.6408"),
                "opening_hours": opening_hours(cuisine),
            },
        )
        item, option = seed_menu(restaurant, chapters)[0]
        seed_history(restaurant, accounts[User.Role.CUSTOMER], item, option, RATINGS[index])


class Command(BaseCommand):
    help = "Seed the isolated FoodRush development demo database."

    def add_arguments(self, parser):
        parser.add_argument("--confirm-disposable", action="store_true", help="Confirm this database is for demo data only.")

    def handle(self, *args, **options):
        if not options["confirm_disposable"]:
            raise CommandError("Pass --confirm-disposable after selecting the dedicated demo database.")
        with transaction.atomic():
            verify_demo_database()
            restaurants_before = Restaurant.objects.count()
            dishes_before = MenuItem.objects.count()
            seed_catalog()
            restaurants_created = Restaurant.objects.count() - restaurants_before
            dishes_created = MenuItem.objects.count() - dishes_before
        self.stdout.write(self.style.SUCCESS(
            f"Demo catalog ready. Created {restaurants_created} restaurants and {dishes_created} dishes."
        ))
