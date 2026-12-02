from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.menu.models import MenuItem
from .models import Cart, CartLine
from .permissions import IsCustomer
from .serializers import CartLineSerializer
from .services import selected_options, line_price

def get_cart(user):
    return Cart.objects.get_or_create(user=user)[0]

def cart_payload(cart):
    lines = list(cart.lines.select_related("item", "item__category").prefetch_related("item__option_groups"))
    subtotal = sum((line_price(line)[0] * line.quantity for line in lines), start=0)
    delivery_fee = cart.restaurant.delivery_fee if cart.restaurant_id else 0
    return {"restaurant": cart.restaurant_id, "delivery_fee": str(delivery_fee), "lines": CartLineSerializer(lines, many=True).data, "subtotal": str(subtotal)}

class CartView(APIView):
    permission_classes = [IsCustomer]
    def get(self, request):
        return Response(cart_payload(get_cart(request.user)))
    def delete(self, request):
        cart = get_cart(request.user)
        cart.lines.all().delete()
        cart.restaurant = None
        cart.save(update_fields=["restaurant", "updated_at"])
        return Response(status=status.HTTP_204_NO_CONTENT)

class CartLineView(APIView):
    permission_classes = [IsCustomer]
    def post(self, request, line_id=None):
        item_id = request.data.get("item_id")
        quantity = request.data.get("quantity", 1)
        option_ids = request.data.get("selected_options", [])
        if not isinstance(quantity, int) or quantity < 1 or quantity > 99:
            return Response({"quantity": "Quantity must be between 1 and 99."}, status=400)
        item = get_object_or_404(MenuItem.objects.select_related("category__restaurant"), pk=item_id, is_available=True, category__is_active=True, category__restaurant__is_published=True, category__restaurant__is_suspended=False)
        selected_options(item, option_ids)
        cart = get_cart(request.user)
        if cart.restaurant_id and cart.restaurant_id != item.category.restaurant_id and cart.lines.exists():
            return Response({"detail": "A cart can contain items from one restaurant. Clear it before switching."}, status=409)
        with transaction.atomic():
            if cart.restaurant_id != item.category.restaurant_id:
                cart.restaurant = item.category.restaurant
                cart.save(update_fields=["restaurant", "updated_at"])
            line = CartLine.objects.create(cart=cart, item=item, quantity=quantity, selected_option_ids=option_ids)
        return Response(cart_payload(cart), status=status.HTTP_201_CREATED)
    def patch(self, request, line_id=None):
        line = get_object_or_404(CartLine.objects.select_related("item"), pk=line_id, cart__user=request.user)
        quantity = request.data.get("quantity")
        if not isinstance(quantity, int) or quantity < 1 or quantity > 99:
            return Response({"quantity": "Quantity must be between 1 and 99."}, status=400)
        line.quantity = quantity
        line.save(update_fields=["quantity"])
        return Response(cart_payload(line.cart))
    def delete(self, request, line_id=None):
        line = get_object_or_404(CartLine.objects.select_related("cart"), pk=line_id, cart__user=request.user)
        cart = line.cart
        line.delete()
        if not cart.lines.exists():
            cart.restaurant = None
            cart.save(update_fields=["restaurant", "updated_at"])
        return Response(cart_payload(cart))
