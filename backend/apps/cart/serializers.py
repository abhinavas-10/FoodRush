from rest_framework import serializers
from .models import CartLine
from .services import line_price

class CartLineSerializer(serializers.ModelSerializer):
    item_id = serializers.IntegerField(source="item.id", read_only=True)
    name = serializers.CharField(source="item.name", read_only=True)
    image_url = serializers.CharField(source="item.image_url", read_only=True)
    unit_price = serializers.SerializerMethodField()
    selected_options = serializers.SerializerMethodField()
    class Meta:
        model = CartLine
        fields = ["id", "item_id", "name", "image_url", "quantity", "selected_options", "unit_price"]
    def get_unit_price(self, obj):
        return str(line_price(obj)[0])
    def get_selected_options(self, obj):
        return [{"id": o.id, "name": o.name, "price_delta": str(o.price_delta)} for o in line_price(obj)[1]]
