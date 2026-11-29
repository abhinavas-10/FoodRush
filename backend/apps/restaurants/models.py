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
    rating = models.DecimalField(max_digits=2, decimal_places=1, default=4.5)
    delivery_minutes = models.PositiveSmallIntegerField(default=30)
    delivery_fee = models.DecimalField(max_digits=7, decimal_places=2, default=0)
    is_published = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["-rating", "name"]
    def __str__(self):
        return self.name
