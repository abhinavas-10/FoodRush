from decimal import Decimal, ROUND_HALF_UP
from django.db.models import Sum
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from .models import Coupon, CouponRedemption

def evaluate_coupon(coupon, user, restaurant, subtotal, delivery_fee, lock=False):
    now=timezone.now()
    if not coupon.is_active or (coupon.starts_at and coupon.starts_at>now) or (coupon.expires_at and coupon.expires_at<=now): raise ValidationError({"coupon":"This coupon is not currently valid."})
    if coupon.restaurant_id and coupon.restaurant_id!=restaurant.pk: raise ValidationError({"coupon":"This coupon is for another restaurant."})
    if subtotal<coupon.minimum_subtotal: raise ValidationError({"coupon":"Order does not meet this coupon's minimum."})
    usage=CouponRedemption.objects.filter(coupon=coupon)
    if lock: usage=usage.select_for_update()
    if coupon.usage_limit is not None and usage.count()>=coupon.usage_limit: raise ValidationError({"coupon":"This coupon has reached its usage limit."})
    customer_usage=usage.filter(customer=user)
    if customer_usage.count()>=coupon.per_customer_limit: raise ValidationError({"coupon":"You have already used this coupon the maximum number of times."})
    if coupon.first_order_only and user.orders.exclude(status__in=["cancelled","rejected"]).exists(): raise ValidationError({"coupon":"This offer is limited to a customer's first order."})
    if coupon.kind==Coupon.Kind.PERCENT: discount=(subtotal*coupon.value/Decimal("100"))
    elif coupon.kind==Coupon.Kind.FIXED: discount=coupon.value
    else: discount=delivery_fee
    if coupon.max_discount is not None: discount=min(discount,coupon.max_discount)
    discount=min(discount,subtotal+delivery_fee).quantize(Decimal("0.01"),rounding=ROUND_HALF_UP)
    return discount
