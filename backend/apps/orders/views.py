from collections import Counter
from decimal import Decimal
from django.conf import settings
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from datetime import timedelta
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.cart.models import Cart
from apps.cart.models import CartLine
from apps.cart.views import cart_payload
from apps.cart.permissions import IsCustomer
from apps.cart.services import line_price, selected_options
from apps.menu.models import MenuItem
from apps.menu.availability import item_is_scheduled_now
from apps.coupons.models import Coupon, CouponRedemption
from apps.coupons.services import evaluate_coupon
from .models import Order, OrderLine, OrderStatusHistory
from .serializers import OrderSerializer
from .events import schedule_order_update

def optional_coordinate(value,name,minimum,maximum):
    if value in (None,""): return None
    try: number=Decimal(str(value))
    except Exception: raise ValidationError({name:"Enter a valid coordinate."})
    if not number.is_finite() or number<minimum or number>maximum: raise ValidationError({name:"Coordinate is outside the valid range."})
    return number

class OrderListCreateView(APIView):
    permission_classes = [IsCustomer]
    def get(self, request):
        orders = Order.objects.filter(customer=request.user).select_related("restaurant", "delivery_partner__delivery_profile").prefetch_related("lines", "status_history")
        return Response(OrderSerializer(orders, many=True).data)
    def post(self, request):
        address = str(request.data.get("delivery_address", "")).strip()
        if len(address) < 8 or len(address) > 500:
            raise ValidationError({"delivery_address": "Enter a delivery address between 8 and 500 characters."})
        payment_method=request.data.get("payment_method",Order.PaymentMethod.COD)
        if payment_method == Order.PaymentMethod.ONLINE and not settings.ONLINE_PAYMENTS_ENABLED:
            raise ValidationError({"payment_method": "Online Payment — Coming Soon. Place a demo order without payment."})
        if payment_method not in {Order.PaymentMethod.COD,Order.PaymentMethod.ONLINE}:
            raise ValidationError({"payment_method":"Choose cash on delivery or online test payment."})
        delivery_latitude=optional_coordinate(request.data.get("delivery_latitude"),"delivery_latitude",Decimal("-90"),Decimal("90"))
        delivery_longitude=optional_coordinate(request.data.get("delivery_longitude"),"delivery_longitude",Decimal("-180"),Decimal("180"))
        if (delivery_latitude is None)!=(delivery_longitude is None): raise ValidationError({"delivery_location":"Send both latitude and longitude, or neither."})
        try:
            with transaction.atomic():
                # Lock only the cart row; restaurant is nullable and PostgreSQL rejects
                # SELECT FOR UPDATE across the nullable side of an outer join.
                cart = get_object_or_404(Cart.objects.select_for_update(), user=request.user)
                lines = list(cart.lines.select_for_update())
                if not lines or not cart.restaurant_id:
                    raise ValidationError({"cart": "Add items before placing an order."})
                if not cart.restaurant.is_published or cart.restaurant.is_suspended or not cart.restaurant.is_open:
                    raise ValidationError({"cart": "This restaurant is not currently accepting orders."})
                snapshots = []
                subtotal = Decimal("0.00")
                quantities = Counter()
                for line in lines:
                    quantities[line.item_id] += line.quantity
                items = {
                    item.pk: item
                    for item in MenuItem.objects.select_for_update(of=("self",))
                    .filter(pk__in=quantities).order_by("pk").select_related("category")
                    .prefetch_related("option_groups")
                }
                for item_id, quantity in quantities.items():
                    item = items[item_id]
                    if not item.is_available or not item.category.is_active or item.category.restaurant_id != cart.restaurant_id or not item_is_scheduled_now(item) or (item.stock_quantity is not None and item.stock_quantity < quantity):
                        raise ValidationError({"cart": "A cart item is no longer available."})
                for line in lines:
                    item = items[line.item_id]
                    line.item = item
                    unit_price, options = line_price(line)
                    subtotal += unit_price * line.quantity
                    snapshots.append((line, item, unit_price, [{"id": option.id, "name": option.name, "price_delta": str(option.price_delta)} for option in options]))
                coupon=None;discount=Decimal("0.00")
                coupon_code=str(request.data.get("coupon_code","")).strip().upper()
                if coupon_code:
                    coupon=get_object_or_404(Coupon.objects.select_for_update(),code__iexact=coupon_code)
                    discount=evaluate_coupon(coupon,request.user,cart.restaurant,subtotal,cart.restaurant.delivery_fee,lock=True)
                delivery_fee = cart.restaurant.delivery_fee
                eta=timezone.now()+timedelta(minutes=cart.restaurant.delivery_minutes+25)
                if coupon and coupon.kind==Coupon.Kind.FREE_DELIVERY:
                    discount=min(discount,delivery_fee);delivery_fee=Decimal("0.00")
                order = Order.objects.create(customer=request.user, restaurant=cart.restaurant, delivery_address=address, delivery_latitude=delivery_latitude, delivery_longitude=delivery_longitude, subtotal=subtotal, delivery_fee=delivery_fee, discount_amount=discount, applied_coupon=coupon, total=max(Decimal("0.00"),subtotal + delivery_fee - (discount if not coupon or coupon.kind!=Coupon.Kind.FREE_DELIVERY else Decimal("0.00"))), payment_method=payment_method, payment_status=Order.PaymentState.PENDING if payment_method==Order.PaymentMethod.ONLINE else Order.PaymentState.PAY_ON_DELIVERY,estimated_delivery_at=eta)
                OrderStatusHistory.objects.create(order=order, status=order.status, changed_by=request.user, note="Order placed")
                OrderLine.objects.bulk_create([OrderLine(order=order, menu_item=item, item_name=item.name, quantity=line.quantity, unit_price=unit_price, options_snapshot=options) for line, item, unit_price, options in snapshots])
                if coupon:
                    CouponRedemption.objects.create(coupon=coupon,customer=request.user,order=order,discount_amount=discount)
                for item_id, quantity in quantities.items():
                    item = items[item_id]
                    if item.stock_quantity is not None:
                        item.stock_quantity -= quantity
                        if item.stock_quantity==0:item.is_available=False
                        item.save(update_fields=["stock_quantity","is_available","updated_at"])
                cart.lines.all().delete()
                cart.restaurant = None
                cart.save(update_fields=["restaurant", "updated_at"])
                schedule_order_update(order.pk)
        except ValidationError:
            raise
        order = Order.objects.select_related("restaurant", "delivery_partner__delivery_profile").prefetch_related("lines", "status_history").get(pk=order.pk, customer=request.user)
        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)

class OrderDetailView(APIView):
    permission_classes = [IsCustomer]
    def get(self, request, pk):
        order = get_object_or_404(Order.objects.select_related("restaurant", "delivery_partner__delivery_profile").prefetch_related("lines", "status_history"), pk=pk, customer=request.user)
        return Response(OrderSerializer(order).data)

class OrderCancelView(APIView):
    permission_classes = [IsCustomer]
    def post(self, request, pk):
        with transaction.atomic():
            order=get_object_or_404(Order.objects.select_for_update(),pk=pk,customer=request.user)
            if order.status!=Order.Status.PLACED:
                raise ValidationError({"status":"Only placed orders can be cancelled."})
            if order.payment_method==Order.PaymentMethod.ONLINE:
                raise ValidationError({"status":"Online payment orders cannot be cancelled through this endpoint. Contact support for help."})
            previous=order.status
            order.status=Order.Status.CANCELLED
            order.save(update_fields=["status","payment_status","updated_at"])
            OrderStatusHistory.objects.create(order=order,previous_status=previous,status=order.status,changed_by=request.user,note="Customer cancelled")
            from apps.coupons.models import CouponRedemption
            CouponRedemption.objects.filter(order=order).delete()
            schedule_order_update(order.pk)
        order=Order.objects.select_related("restaurant", "delivery_partner__delivery_profile").prefetch_related("lines","status_history").get(pk=order.pk)
        return Response(OrderSerializer(order).data)

class OrderReorderView(APIView):
    permission_classes=[IsCustomer]
    def post(self,request,pk):
        with transaction.atomic():
            order=get_object_or_404(Order.objects.select_for_update().select_related("restaurant").prefetch_related("lines"),pk=pk,customer=request.user)
            restaurant=order.restaurant
            if not restaurant.is_published or restaurant.is_suspended or not restaurant.is_open:raise ValidationError({"restaurant":"This restaurant is not accepting orders right now."})
            cart,_=Cart.objects.select_for_update().get_or_create(user=request.user)
            if cart.restaurant_id and cart.restaurant_id!=restaurant.pk and cart.lines.exists():raise ValidationError({"cart":"Clear your current cart before reordering from another restaurant."})
            snapshots=[]
            lines=list(order.lines.select_related("menu_item__category").prefetch_related("menu_item__option_groups__options"))
            if not lines:raise ValidationError({"order":"This order has no reusable items."})
            for line in lines:
                item=line.menu_item
                if not item or not item.is_available or not item.category.is_active or item.category.restaurant_id!=restaurant.pk:raise ValidationError({"items":f"{line.item_name} is no longer available."})
                option_ids=[choice.get("id") for choice in line.options_snapshot if isinstance(choice,dict) and isinstance(choice.get("id"),int)]
                selected_options(item,option_ids)
                snapshots.append((item,line.quantity,option_ids))
            cart.restaurant=restaurant;cart.save(update_fields=["restaurant","updated_at"])
            CartLine.objects.bulk_create([CartLine(cart=cart,item=item,quantity=quantity,selected_option_ids=option_ids) for item,quantity,option_ids in snapshots])
        return Response(cart_payload(cart),status=status.HTTP_201_CREATED)
