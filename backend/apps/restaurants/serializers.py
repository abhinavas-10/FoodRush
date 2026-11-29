from rest_framework import serializers
from .models import Restaurant
class RestaurantSerializer(serializers.ModelSerializer):
    class Meta:
        model = Restaurant
        fields = ["id", "name", "slug", "description", "address", "cuisine", "image_url", "rating", "delivery_minutes", "delivery_fee"]
