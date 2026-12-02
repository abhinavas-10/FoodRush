from django.conf import settings
from django.db import models

class CustomerPreference(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="food_preferences")
    favorite_cuisines = models.JSONField(default=list, blank=True)
    vegetarian = models.BooleanField(null=True, blank=True)
    preferred_min_price = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    preferred_max_price = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

class FavoriteRestaurant(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="favorite_restaurants")
    restaurant = models.ForeignKey("restaurants.Restaurant", on_delete=models.CASCADE, related_name="favorited_by")
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "restaurant"], name="unique_user_favorite_restaurant")]

class FavoriteMenuItem(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="favorite_menu_items")
    item = models.ForeignKey("menu.MenuItem", on_delete=models.CASCADE, related_name="favorited_by")
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "item"], name="unique_user_favorite_menu_item")]

class ViewedMenuItem(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="viewed_menu_items")
    item = models.ForeignKey("menu.MenuItem", on_delete=models.CASCADE, related_name="views")
    viewed_at = models.DateTimeField(auto_now=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "item"], name="unique_user_viewed_menu_item")]
        indexes = [models.Index(fields=["user", "-viewed_at"])]

class SavedDeliveryAddress(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="saved_delivery_addresses")
    label = models.CharField(max_length=40)
    address = models.CharField(max_length=500)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering=["-is_default","-created_at"]
        constraints=[models.UniqueConstraint(fields=["user","label"],name="unique_user_address_label")]
