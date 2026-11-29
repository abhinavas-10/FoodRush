from django.contrib.auth.models import AbstractUser
from django.db import models
class User(AbstractUser):
    class Role(models.TextChoices):
        CUSTOMER = "customer", "Customer"
        OWNER = "owner", "Restaurant owner"
        PARTNER = "partner", "Delivery partner"
        ADMIN = "admin", "Admin"
    email = models.EmailField(unique=True)
    role = models.CharField(max_length=16, choices=Role.choices, default=Role.CUSTOMER)
    REQUIRED_FIELDS = ["email"]
