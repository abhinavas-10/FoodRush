from decimal import Decimal
from django.db import transaction
from django.db.models import Count
from django.utils.dateparse import parse_datetime
from django.utils import timezone
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.cart.permissions import IsCustomer, IsPlatformAdmin
from apps.cart.models import Cart
from apps.cart.services import line_price
from .models import Coupon
from .services import evaluate_coupon

class CouponPreviewView(APIView):
    permission_classes=[IsCustomer]
    def post(self,request):
        code=str(request.data.get("code","")).strip().upper()
        if not code or len(code)>32: raise ValidationError({"code":"Enter a valid coupon code."})
        with transaction.atomic():
            cart=get_object_or_404(Cart.objects.select_related("restaurant"),user=request.user)
            if not cart.restaurant_id: raise ValidationError({"cart":"Your cart is empty."})
            subtotal=Decimal("0")
            for line in cart.lines.select_related("item").prefetch_related("item__option_groups__options"):
                unit,_=line_price(line);subtotal+=unit*line.quantity
            coupon=get_object_or_404(Coupon,code__iexact=code)
            discount=evaluate_coupon(coupon,request.user,cart.restaurant,subtotal,cart.restaurant.delivery_fee)
        return Response({"code":coupon.code,"discount_amount":str(discount),"subtotal":str(subtotal),"delivery_fee":str(cart.restaurant.delivery_fee),"total":str(max(Decimal("0"),subtotal+cart.restaurant.delivery_fee-discount))})

class AdminCouponsView(APIView):
    permission_classes=[IsPlatformAdmin]
    def get(self,request):
        qs=Coupon.objects.select_related("restaurant").annotate(redemption_count=Count("redemptions")).order_by("-created_at")
        return Response([{"id":c.id,"code":c.code,"kind":c.kind,"value":str(c.value),"max_discount":str(c.max_discount) if c.max_discount is not None else None,"minimum_subtotal":str(c.minimum_subtotal),"restaurant":c.restaurant_id,"expires_at":c.expires_at,"usage_limit":c.usage_limit,"per_customer_limit":c.per_customer_limit,"is_active":c.is_active,"redemptions":c.redemption_count} for c in qs[:200]])
    def post(self,request):
        allowed={"code","kind","value","max_discount","minimum_subtotal","restaurant","starts_at","expires_at","usage_limit","per_customer_limit","first_order_only","is_active"}
        if set(request.data)-allowed: raise ValidationError({"detail":"Unsupported coupon fields."})
        import re
        data=request.data.copy();data["code"]=str(data.get("code","")).strip().upper()
        if not re.fullmatch(r"[A-Z0-9_-]{3,32}",data["code"]):raise ValidationError({"code":"Use 3–32 letters, numbers, hyphens or underscores."})
        if data.get("kind") not in Coupon.Kind.values: raise ValidationError({"kind":"Choose percent, fixed, or free_delivery."})
        try:
            data["value"]=Decimal(str(data.get("value",0)));data["minimum_subtotal"]=Decimal(str(data.get("minimum_subtotal",0)))
            if data["value"]<0 or data["minimum_subtotal"]<0 or data["kind"]==Coupon.Kind.PERCENT and data["value"]>100: raise ValueError()
        except Exception: raise ValidationError({"value":"Enter a non-negative value (percentage cannot exceed 100)."})
        for field in ("starts_at","expires_at"):
            if data.get(field):
                parsed=parse_datetime(str(data[field]))
                if parsed is None:raise ValidationError({field:"Use an ISO 8601 date and time."})
                if timezone.is_naive(parsed):parsed=timezone.make_aware(parsed)
                data[field]=parsed
            elif field in data:data[field]=None
        if data.get("starts_at") and data.get("expires_at") and data["starts_at"]>=data["expires_at"]:raise ValidationError({"expires_at":"Expiry must be after the start time."})
        try:
            if isinstance(data.get("per_customer_limit"),bool) or isinstance(data.get("usage_limit"),bool):raise ValueError()
            data["per_customer_limit"]=int(data.get("per_customer_limit",1))
            if data.get("usage_limit") not in (None,""):data["usage_limit"]=int(data["usage_limit"])
            elif "usage_limit" in data:data["usage_limit"]=None
        except (TypeError,ValueError):raise ValidationError({"usage_limit":"Usage limits must be whole numbers."})
        if data["per_customer_limit"]<1 or data["per_customer_limit"]>100:raise ValidationError({"per_customer_limit":"Use a value from 1 to 100."})
        if data.get("usage_limit") is not None and data["usage_limit"]<0:raise ValidationError({"usage_limit":"Use a non-negative integer or null."})
        for field in ("minimum_subtotal","max_discount"):
            if data.get(field) not in (None,""):
                data[field]=Decimal(str(data[field]))
                if data[field]<0:raise ValidationError({field:"Use a non-negative amount."})
            elif field in data:data[field]=None if field=="max_discount" else Decimal("0")
        for field in ("first_order_only","is_active"):
            if field in data and not isinstance(data[field],bool):raise ValidationError({field:"Use true or false."})
        if "restaurant" in data and data["restaurant"] not in (None,""):
            from apps.restaurants.models import Restaurant
            try:data["restaurant_id"]=int(data.pop("restaurant"))
            except (TypeError,ValueError):raise ValidationError({"restaurant":"Use a valid restaurant ID."})
            if not Restaurant.objects.filter(pk=data["restaurant_id"]).exists():raise ValidationError({"restaurant":"Restaurant does not exist."})
        elif "restaurant" in data:
            data.pop("restaurant");data["restaurant_id"]=None
        coupon=Coupon.objects.create(**data)
        return Response({"id":coupon.id,"code":coupon.code},status=201)
    def patch(self,request,pk):
        coupon=get_object_or_404(Coupon,pk=pk)
        if set(request.data)-{"is_active","expires_at","usage_limit","per_customer_limit","max_discount","minimum_subtotal"}: raise ValidationError({"detail":"Only status, expiry, limits and caps can be edited."})
        for key,value in request.data.items():
            if key=="is_active" and not isinstance(value,bool):raise ValidationError({key:"Use true or false."})
            if key in {"minimum_subtotal","max_discount"} and value not in (None,""):
                try:value=Decimal(str(value))
                except Exception:raise ValidationError({key:"Enter a valid amount."})
                if value<0:raise ValidationError({key:"Use a non-negative amount."})
            if key=="expires_at" and value:
                value=parse_datetime(str(value))
                if value is None:raise ValidationError({key:"Use an ISO 8601 date and time."})
                if timezone.is_naive(value):value=timezone.make_aware(value)
            if key=="usage_limit" and value is not None and (not isinstance(value,int) or isinstance(value,bool) or value<0):raise ValidationError({key:"Use a non-negative integer or null."})
            if key=="per_customer_limit" and (not isinstance(value,int) or isinstance(value,bool) or value<1 or value>100):raise ValidationError({key:"Use a value from 1 to 100."})
            setattr(coupon,key,value)
        if coupon.starts_at and coupon.expires_at and coupon.starts_at>=coupon.expires_at:raise ValidationError({"expires_at":"Expiry must be after the start time."})
        coupon.save();return Response({"id":coupon.id,"code":coupon.code,"is_active":coupon.is_active})
