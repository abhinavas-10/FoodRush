from django.contrib.auth.models import AbstractUser
from django.db import models
class User(AbstractUser):
    class Role(models.TextChoices):
        CUSTOMER = "customer", "Customer"
        OWNER = "restaurant_owner", "Restaurant owner"
        PARTNER = "delivery_partner", "Delivery partner"
        ADMIN = "admin", "Admin"
        LEGACY_OWNER = "owner", "Legacy restaurant owner"
        LEGACY_PARTNER = "partner", "Legacy delivery partner"
    email = models.EmailField(unique=True)
    role = models.CharField(max_length=16, choices=Role.choices, default=Role.CUSTOMER)
    REQUIRED_FIELDS = ["email"]
