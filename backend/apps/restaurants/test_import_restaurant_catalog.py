from decimal import Decimal
from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from apps.accounts.models import User
from apps.delivery.models import DeliveryAssignment
from apps.menu.models import MenuCategory, MenuItem, MenuOption, MenuOptionGroup
from apps.orders.models import Order
from apps.payments.models import PaymentTransaction
from apps.restaurants.management.demo_catalog import CATALOG
from apps.restaurants.management.demo_images import DISH_ASSETS, asset_url
from apps.restaurants.models import Restaurant
from apps.reviews.models import Review


class ImportRestaurantCatalogTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            username="catalog-owner", email="catalog-owner@example.com",
            password="private-test-password", role=User.Role.OWNER,
        )

    def run_import(self, **options):
        output = StringIO()
        call_command("import_restaurant_catalog", owner_email=self.owner.email, stdout=output, **options)
        return output.getvalue()

    def test_requires_explicit_eligible_existing_owner(self):
        with self.assertRaisesMessage(CommandError, "Designate an existing"):
            call_command("import_restaurant_catalog")
        with self.assertRaisesMessage(CommandError, "Catalog owner not found"):
            call_command("import_restaurant_catalog", owner_email="missing@example.com")
        self.owner.is_staff = True
        self.owner.save(update_fields=["is_staff"])
        with self.assertRaisesMessage(CommandError, "non-privileged"):
            self.run_import()
        self.assertFalse(Restaurant.objects.exists())

    def test_rejects_known_development_seed_owner(self):
        self.owner.email = "owner@foodrush.test"
        self.owner.save(update_fields=["email"])
        with self.assertRaisesMessage(CommandError, "known development"):
            self.run_import()

    def test_owner_can_be_designated_by_environment(self):
        with patch.dict("os.environ", {"FOODRUSH_CATALOG_OWNER_EMAIL": self.owner.email}):
            output = StringIO()
            call_command("import_restaurant_catalog", dry_run=True, stdout=output)
        self.assertIn("would create 10 unpublished restaurants", output.getvalue())
        self.assertFalse(Restaurant.objects.exists())

    @override_settings(DEBUG=False)
    def test_dry_run_under_production_debug_setting_never_writes(self):
        output = self.run_import(dry_run=True)
        self.assertIn("would create 10 unpublished restaurants, 30 categories, 120 dishes", output)
        self.assertEqual(Restaurant.objects.count(), 0)
        self.assertEqual(MenuItem.objects.count(), 0)
        self.assertEqual(User.objects.count(), 1)

    @override_settings(DEBUG=False)
    def test_import_is_idempotent_and_does_not_create_demo_activity(self):
        output = self.run_import()
        self.assertIn("Created 10 unpublished restaurants, 30 categories, 120 dishes", output)
        self.assertEqual(Restaurant.objects.count(), 10)
        self.assertEqual(MenuCategory.objects.count(), 30)
        self.assertEqual(MenuItem.objects.count(), 120)
        self.assertEqual(MenuOptionGroup.objects.count(), 30)
        self.assertEqual(MenuOption.objects.count(), 60)
        self.assertEqual(User.objects.count(), 1)
        self.assertFalse(Order.objects.exists())
        self.assertFalse(Review.objects.exists())
        self.assertFalse(PaymentTransaction.objects.exists())
        self.assertFalse(DeliveryAssignment.objects.exists())

        restaurant = Restaurant.objects.get(slug="mango-tree-kitchen")
        self.assertEqual(restaurant.owner, self.owner)
        self.assertFalse(restaurant.is_published)
        self.assertFalse(restaurant.is_open)
        self.assertEqual(restaurant.rating, Decimal("0.0"))
        item = MenuItem.objects.get(category__restaurant=restaurant, name="Paneer tikka")
        self.assertEqual(item.description, "Yogurt-marinated paneer with peppers and mint chutney")
        self.assertEqual(item.price, Decimal("219.00"))
        self.assertEqual(item.image_url, asset_url(DISH_ASSETS["Paneer tikka"]))
        self.assertEqual(
            list(item.option_groups.get(name="Serving size").options.values_list("name", "price_delta")),
            [("Regular", Decimal("0.00")), ("Large", Decimal("65.00"))],
        )

        restaurant.description = "Owner edited this listing"
        restaurant.save(update_fields=["description"])
        item.price = Decimal("777.00")
        item.save(update_fields=["price"])
        self.assertIn("Created 0 unpublished restaurants", self.run_import())
        self.assertEqual(Restaurant.objects.count(), 10)
        self.assertEqual(MenuItem.objects.count(), 120)
        restaurant.refresh_from_db()
        item.refresh_from_db()
        self.assertEqual(restaurant.description, "Owner edited this listing")
        self.assertEqual(item.price, Decimal("777.00"))

    def test_existing_owner_listing_is_untouched_and_foreign_slug_aborts(self):
        slug = CATALOG[0][1]
        existing = Restaurant.objects.create(
            owner=self.owner, name="Owner's kitchen", slug=slug,
            address="Owner address", cuisine="Other", image_url="/images/custom.jpg",
        )
        self.assertIn("would create 9 unpublished restaurants", self.run_import(dry_run=True))
        self.run_import()
        existing.refresh_from_db()
        self.assertEqual(existing.name, "Owner's kitchen")
        self.assertFalse(existing.categories.exists())
        self.assertEqual(Restaurant.objects.count(), 10)

        other = User.objects.create_user(
            username="other-owner", email="other-owner@example.com",
            password="another-private-test-password", role=User.Role.OWNER,
        )
        existing.owner = other
        existing.save(update_fields=["owner"])
        with self.assertRaisesMessage(CommandError, "already belong to another owner"):
            self.run_import()
        self.assertEqual(Restaurant.objects.count(), 10)

    def test_failure_rolls_back_new_restaurants(self):
        with patch.object(MenuItem.objects, "create", side_effect=RuntimeError("simulated write failure")):
            with self.assertRaisesMessage(RuntimeError, "simulated write failure"):
                self.run_import()
        self.assertFalse(Restaurant.objects.exists())
        self.assertFalse(MenuCategory.objects.exists())

    def test_foreign_slug_aborts_before_importing_anything(self):
        other = User.objects.create_user(
            username="other-owner", email="other-owner@example.com",
            password="another-private-test-password", role=User.Role.OWNER,
        )
        Restaurant.objects.create(
            owner=other, name="Existing kitchen", slug=CATALOG[-1][1],
            address="Existing address", cuisine="Other", image_url="/images/custom.jpg",
        )
        with self.assertRaisesMessage(CommandError, "already belong to another owner"):
            self.run_import()
        self.assertEqual(Restaurant.objects.count(), 1)
        self.assertFalse(MenuItem.objects.exists())
