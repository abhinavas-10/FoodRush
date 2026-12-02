from rest_framework import serializers
from .models import Review
class ReviewSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source="customer.username", read_only=True)
    class Meta:
        model = Review
        fields = ["id", "order", "restaurant", "menu_item", "customer_name", "rating", "body", "image_url", "owner_reply", "replied_at", "created_at"]
        read_only_fields = ["order", "restaurant", "customer_name", "owner_reply", "replied_at", "created_at"]
