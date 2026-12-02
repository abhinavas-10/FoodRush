from django.db import models
from apps.restaurants.models import Restaurant
class MenuCategory(models.Model):
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name="categories")
    name = models.CharField(max_length=100)
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True, db_index=True)
    class Meta:
        ordering = ["sort_order", "name"]
        unique_together = [("restaurant", "name")]
    def __str__(self):
        return f"{self.restaurant.name}: {self.name}"
class MenuItem(models.Model):
    category = models.ForeignKey(MenuCategory, on_delete=models.CASCADE, related_name="items")
    name = models.CharField(max_length=140)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    discount_price = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    image_url = models.URLField(blank=True)
    is_vegetarian = models.BooleanField(default=False)
    dietary_tags = models.JSONField(default=list, blank=True, help_text="Restaurant-provided dietary tags only; no inferred nutrition claims.")
    stock_quantity = models.PositiveIntegerField(null=True, blank=True, help_text="Leave blank for untracked stock.")
    available_from = models.TimeField(null=True, blank=True)
    available_until = models.TimeField(null=True, blank=True)
    is_available = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        ordering = ["name"]
        indexes = [models.Index(fields=["category", "is_available"]), models.Index(fields=["is_vegetarian", "is_available"]), models.Index(fields=["price"])]
    @property
    def effective_price(self):
        return self.discount_price if self.discount_price is not None and self.discount_price < self.price else self.price
    def __str__(self):
        return self.name

class MenuOptionGroup(models.Model):
    item = models.ForeignKey(MenuItem, on_delete=models.CASCADE, related_name="option_groups")
    name = models.CharField(max_length=100)
    required = models.BooleanField(default=False)
    min_select = models.PositiveSmallIntegerField(default=0)
    max_select = models.PositiveSmallIntegerField(default=1)
    def __str__(self):
        return f"{self.item.name}: {self.name}"

class MenuOption(models.Model):
    group = models.ForeignKey(MenuOptionGroup, on_delete=models.CASCADE, related_name="options")
    name = models.CharField(max_length=100)
    price_delta = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    is_available = models.BooleanField(default=True)
    def __str__(self):
        return self.name
