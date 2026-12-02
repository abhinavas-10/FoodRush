from rest_framework import serializers
from django.utils import timezone
from datetime import timedelta
from .models import Order, OrderLine

class OrderLineSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderLine
        fields = ["id", "item_name", "quantity", "unit_price", "options_snapshot"]

class OrderSerializer(serializers.ModelSerializer):
    restaurant_name = serializers.CharField(source="restaurant.name", read_only=True)
    lines = OrderLineSerializer(many=True, read_only=True)
    status_history = serializers.SerializerMethodField()
    restaurant_location = serializers.SerializerMethodField()
    delivery_location = serializers.SerializerMethodField()
    delivery_partner_info = serializers.SerializerMethodField()
    class Meta:
        model = Order
        fields = ["id", "restaurant", "restaurant_name", "status", "delivery_address", "delivery_latitude", "delivery_longitude", "restaurant_location", "delivery_location", "delivery_partner", "delivery_partner_info", "subtotal", "delivery_fee", "discount_amount", "applied_coupon", "total", "payment_method", "payment_status", "estimated_prep_minutes", "estimated_delivery_at", "created_at", "lines", "status_history"]
    def get_restaurant_location(self,obj):
        if obj.restaurant.latitude is None or obj.restaurant.longitude is None:return None
        return {"latitude":str(obj.restaurant.latitude),"longitude":str(obj.restaurant.longitude)}
    def get_delivery_location(self,obj):
        if not obj.delivery_partner_id:return None
        profile=getattr(obj.delivery_partner,"delivery_profile",None)
        if not profile or not profile.is_location_sharing or profile.latitude is None or profile.longitude is None or not profile.location_updated_at or timezone.now()-profile.location_updated_at>timedelta(minutes=2):return None
        return {"latitude":str(profile.latitude),"longitude":str(profile.longitude),"simulated":profile.location_is_simulated}
    def get_delivery_partner_info(self,obj):
        if not obj.delivery_partner_id:return None
        profile=getattr(obj.delivery_partner,"delivery_profile",None)
        return {"name":obj.delivery_partner.username,"phone":profile.phone if profile else ""}
    def get_status_history(self,obj):
        return [{"status":entry.status,"note":entry.note,"created_at":entry.created_at} for entry in obj.status_history.all()]
