"""Import fictional catalog content without creating demo users or activity."""

import os
from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.accounts.models import User
from apps.menu.models import MenuCategory, MenuItem, MenuOption, MenuOptionGroup
from apps.restaurants.management.demo_catalog import CATALOG, DISH_PHOTOS
from apps.restaurants.management.demo_images import DISH_ASSETS, RESTAURANT_ASSETS, asset_url
from apps.restaurants.models import Restaurant


MENU_ART = ("starter", "main", "side")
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


def menu_rows(chapters):
    for chapter_index, (category_name, rows) in enumerate(chapters):
        for item_index, row in enumerate(rows.strip().splitlines()):
            name, price, dietary, description = row.split("|", 3)
            photo = DISH_PHOTOS.get(name)
            image_url = (
                asset_url(DISH_ASSETS[name]) if name in DISH_ASSETS
                else photo_url(photo, 720) if photo
                else f"/images/demo/{MENU_ART[chapter_index]}.svg"
            )
            yield chapter_index, category_name, item_index, name, Decimal(price), dietary, description, image_url


class Command(BaseCommand):
    help = "Import the fictional restaurant/menu catalog for a designated existing owner. Listings start unpublished."

    def add_arguments(self, parser):
        parser.add_argument(
            "--owner-email",
            help="Email of an existing active restaurant owner (or set FOODRUSH_CATALOG_OWNER_EMAIL).",
        )
        parser.add_argument("--dry-run", action="store_true", help="Show planned additions without writing data.")

    def handle(self, *args, **options):
        email = (options["owner_email"] or os.environ.get("FOODRUSH_CATALOG_OWNER_EMAIL") or "").strip()
        if not email:
            raise CommandError(
                "Designate an existing, securely provisioned restaurant owner with --owner-email "
                "or FOODRUSH_CATALOG_OWNER_EMAIL. No account will be created."
            )

        with transaction.atomic():
            owner_query = User.objects.filter(email__iexact=email)
            if not options["dry_run"]:
                # Serialize imports for this owner on PostgreSQL.
                owner_query = owner_query.select_for_update()
            owner = owner_query.first()
            if owner is None:
                raise CommandError("Catalog owner not found. Create and secure a restaurant_owner account first.")
            if (
                not owner.is_active or owner.role != User.Role.OWNER
                or owner.is_staff or owner.is_superuser
                or owner.email.lower() == "owner@foodrush.test"
                or owner.username == "foodrush-owner"
            ):
                raise CommandError(
                    "Catalog owner must be an active, non-privileged restaurant_owner account; "
                    "the known development seed account is not eligible."
                )

            slugs = [entry[1] for entry in CATALOG]
            existing = {
                slug: owner_id
                for slug, owner_id in Restaurant.objects.filter(slug__in=slugs).values_list("slug", "owner_id")
            }
            conflicts = [slug for slug, owner_id in existing.items() if owner_id != owner.pk]
            if conflicts:
                raise CommandError(
                    "Catalog slug(s) already belong to another owner or have no owner: "
                    + ", ".join(sorted(conflicts)) + ". No changes made."
                )

            pending = [entry for entry in CATALOG if entry[1] not in existing]
            categories = sum(len(entry[6]) for entry in pending)
            items = sum(1 for entry in pending for _ in menu_rows(entry[6]))
            groups = sum(len(entry[6]) for entry in pending)
            if options["dry_run"]:
                self.stdout.write(
                    f"Dry run: would create {len(pending)} unpublished restaurants, "
                    f"{categories} categories, {items} dishes, {groups} option groups "
                    f"and {groups * 2} options; would leave {len(existing)} existing restaurants untouched."
                )
                return

            for name, slug, cuisine, area, minutes, photo, chapters in pending:
                index = slugs.index(slug)
                restaurant = Restaurant.objects.create(
                    owner=owner,
                    name=name,
                    slug=slug,
                    cuisine=cuisine,
                    description=f"Fictional demo kitchen serving {cuisine} food in {area}.",
                    address=f"[DEMO] {area}, Bengaluru",
                    image_url=(
                        asset_url(RESTAURANT_ASSETS[slug]) if slug in RESTAURANT_ASSETS
                        else photo_url(photo, 1000)
                    ),
                    rating=Decimal("0.0"),
                    delivery_minutes=minutes,
                    delivery_fee=Decimal(20 + (index % 5) * 5),
                    latitude=Decimal("12.9784"),
                    longitude=Decimal("77.6408"),
                    opening_hours=opening_hours(cuisine),
                    is_open=False,
                    is_published=False,
                )
                for chapter_index, (category_name, rows) in enumerate(chapters):
                    category = MenuCategory.objects.create(
                        restaurant=restaurant, name=category_name, sort_order=chapter_index
                    )
                    for item_index, row in enumerate(rows.strip().splitlines()):
                        dish_name, price, dietary, description = row.split("|", 3)
                        photo_id = DISH_PHOTOS.get(dish_name)
                        image_url = (
                            asset_url(DISH_ASSETS[dish_name]) if dish_name in DISH_ASSETS
                            else photo_url(photo_id, 720) if photo_id
                            else f"/images/demo/{MENU_ART[chapter_index]}.svg"
                        )
                        item = MenuItem.objects.create(
                            category=category,
                            name=dish_name,
                            description=description,
                            price=Decimal(price),
                            is_vegetarian=dietary != "N",
                            dietary_tags=["vegan"] if dietary == "P" else [],
                            image_url=image_url,
                            is_available=(chapter_index, item_index) != (2, 3),
                        )
                        if item_index == 0:
                            group = MenuOptionGroup.objects.create(
                                item=item, name="Serving size", required=True, min_select=1
                            )
                            MenuOption.objects.create(group=group, name="Regular")
                            MenuOption.objects.create(
                                group=group, name="Large", price_delta=Decimal("65.00")
                            )

        self.stdout.write(self.style.SUCCESS(
            f"Created {len(pending)} unpublished restaurants, {categories} categories, "
            f"{items} dishes, {groups} option groups and {groups * 2} options; "
            f"left {len(existing)} existing restaurants untouched."
        ))
