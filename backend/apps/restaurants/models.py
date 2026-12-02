from django.conf import settings
from django.db import models
class Restaurant(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="restaurants")
    name = models.CharField(max_length=140)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    address = models.CharField(max_length=240)
    cuisine = models.CharField(max_length=100, db_index=True)
    image_url = models.URLField()
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    rating = models.DecimalField(max_digits=2, decimal_places=1, default=4.5)
    delivery_minutes = models.PositiveSmallIntegerField(default=30)
    delivery_fee = models.DecimalField(max_digits=7, decimal_places=2, default=0)
    phone = models.CharField(max_length=24, blank=True)
    opening_hours = models.JSONField(default=dict, blank=True)
    is_open = models.BooleanField(default=True, db_index=True)
    is_published = models.BooleanField(default=True, db_index=True)
    is_suspended = models.BooleanField(default=False, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["-rating", "name"]
        indexes = [models.Index(fields=["is_published", "is_suspended", "is_open"])]
    def __str__(self):
        return self.name
