from django.conf import settings
from django.db import models
from apps.restaurants.models import Restaurant
from apps.menu.models import MenuItem

class Cart(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="cart")
    restaurant = models.ForeignKey(Restaurant, on_delete=models.SET_NULL, null=True, blank=True, related_name="carts")
    updated_at = models.DateTimeField(auto_now=True)

class CartLine(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name="lines")
    item = models.ForeignKey(MenuItem, on_delete=models.PROTECT, related_name="cart_lines")
    quantity = models.PositiveSmallIntegerField(default=1)
    selected_option_ids = models.JSONField(default=list, blank=True)
    added_at = models.DateTimeField(auto_now_add=True)
