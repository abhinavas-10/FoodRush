from rest_framework import serializers
from .models import DeliveryPartnerProfile
class DeliveryPartnerProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = DeliveryPartnerProfile
        fields = ["phone","vehicle_type","vehicle_number","is_approved","is_online","is_location_sharing","created_at"]
        read_only_fields = ["is_approved","created_at","is_location_sharing"]
