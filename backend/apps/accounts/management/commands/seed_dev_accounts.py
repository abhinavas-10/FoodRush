import os
from secrets import token_urlsafe

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from apps.delivery.models import DeliveryPartnerProfile
from apps.restaurants.models import Restaurant

User = get_user_model()
PASSWORD = os.environ.get("FOODRUSH_DEMO_PASSWORD") or token_urlsafe(24)
ACCOUNTS = [
    ("foodrush-customer", "customer@foodrush.test", User.Role.CUSTOMER),
    ("foodrush-owner", "owner@foodrush.test", User.Role.OWNER),
    ("foodrush-partner", "partner@foodrush.test", User.Role.PARTNER),
    ("foodrush-admin", "admin@foodrush.test", User.Role.ADMIN),
]

class Command(BaseCommand):
    help = "Create local-only sample users for each FoodRush role."
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("seed_dev_accounts is disabled unless DEBUG=true.")
        created = {}
        created_here = set()
        for username, email, role in ACCOUNTS:
            user = User.objects.filter(username=username, email=email).first()
            if user is None:
                if User.objects.filter(username=username).exists() or User.objects.filter(email=email).exists():
                    raise CommandError(f"A different account already uses the local seed identity {email}; no changes made.")
                user = User.objects.create_user(username=username, email=email, password=PASSWORD, role=role)
                created_here.add(role)
            if role == User.Role.ADMIN and role in created_here:
                user.is_staff = True
                user.is_superuser = True
                user.save(update_fields=["is_staff", "is_superuser"])
            created[role] = user
        DeliveryPartnerProfile.objects.get_or_create(user=created[User.Role.PARTNER], defaults={"is_approved": True, "is_online": True})
        restaurant = Restaurant.objects.filter(slug="mango-tree-kitchen").first()
        if restaurant and restaurant.owner_id is None:
            restaurant.owner = created[User.Role.OWNER]
            restaurant.save(update_fields=["owner", "updated_at"])
        self.stdout.write(self.style.SUCCESS("Development-only FoodRush accounts are ready. Existing accounts were left unchanged."))
        for username, email, role in ACCOUNTS:
            note = f"{email} / {PASSWORD}" if role in created_here else f"{email} (existing, unchanged)"
            self.stdout.write(f"{role}: {note} (username: {username})")
