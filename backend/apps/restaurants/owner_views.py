from datetime import timedelta, date
import csv
import re
from django.core.exceptions import ValidationError as ModelValidationError
from decimal import Decimal
from io import StringIO
from django.db import transaction
from django.db.models import Avg, Count, F, Sum
from django.db.models.functions import ExtractHour
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_time
from rest_framework import status, serializers
from rest_framework.exceptions import ValidationError
from rest_framework.renderers import BaseRenderer
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.cart.permissions import IsRestaurantOwner
from apps.delivery.models import DeliveryAssignment, DeliveryAssignmentHistory
from apps.delivery.assignment import find_available_partner
from apps.menu.models import MenuCategory, MenuItem
from apps.orders.models import Order, OrderLine, OrderStatusHistory
from apps.orders.events import schedule_order_update
from apps.reviews.models import Review
from .models import Restaurant
from .serializers import RestaurantSerializer

def owned_restaurants(user):
    return Restaurant.objects.filter(owner=user, is_suspended=False)

def menu_price(value):
    # Match the database precision and reject NaN/Infinity before comparisons
    # or writes. Decimal() alone accepts values the database cannot store.
    return serializers.DecimalField(max_digits=8, decimal_places=2).run_validation(value)

class OwnerSummaryView(APIView):
    permission_classes = [IsRestaurantOwner]
    def get(self, request):
        restaurants = owned_restaurants(request.user)
        restaurant_ids = restaurants.values_list("id", flat=True)
        orders = Order.objects.filter(restaurant_id__in=restaurant_ids)
        today = timezone.localdate()
        start_week = today - timedelta(days=today.weekday())
        start_month = today.replace(day=1)
        completed = orders.filter(status=Order.Status.DELIVERED,payment_status__in=[Order.PaymentState.PAID,Order.PaymentState.PAY_ON_DELIVERY])
        def sales(since):
            totals=completed.filter(created_at__date__gte=since).aggregate(subtotal=Sum("subtotal"),discount=Sum("discount_amount"))
            return (totals["subtotal"] or Decimal("0.00"))-(totals["discount"] or Decimal("0.00"))
        best = OrderLine.objects.filter(order__in=completed).values("item_name").annotate(units=Sum("quantity")).order_by("-units")[:5]
        recent = Review.objects.filter(restaurant_id__in=restaurant_ids, is_published=True).select_related("customer", "restaurant")[:6]
        return Response({"restaurants": RestaurantSerializer(restaurants, many=True).data,
            "open_orders": orders.filter(status__in=[Order.Status.PLACED, Order.Status.ACCEPTED, Order.Status.CONFIRMED, Order.Status.PREPARING, Order.Status.READY_FOR_PICKUP]).count(),
            "sales": {"today": f"{sales(today):.2f}", "week": f"{sales(start_week):.2f}", "month": f"{sales(start_month):.2f}"},
            "best_sellers": list(best), "recent_reviews": [{"id":r.id,"customer":r.customer.username,"restaurant":r.restaurant.name,"rating":r.rating,"body":r.body,"owner_reply":r.owner_reply,"created_at":r.created_at} for r in recent]})

class OwnerAnalyticsCSVRenderer(BaseRenderer):
    media_type = "text/csv"
    format = "csv"
    charset = None

    def render(self, data, accepted_media_type=None, renderer_context=None):
        output = StringIO(newline="")
        writer = csv.writer(output)
        writer.writerow(["metric", "value"])
        writer.writerows((key, str(value)) for key, value in (data or {}).items())
        return output.getvalue().encode("utf-8")


class OwnerAnalyticsView(APIView):
    permission_classes=[IsRestaurantOwner]
    renderer_classes = [*APIView.renderer_classes, OwnerAnalyticsCSVRenderer]
    def get(self,request):
        ids=owned_restaurants(request.user).values_list("id",flat=True)
        orders=Order.objects.filter(restaurant_id__in=ids)
        since=request.query_params.get("since");until=request.query_params.get("until")
        try:
            if since:since=date.fromisoformat(since);orders=orders.filter(created_at__date__gte=since)
            if until:until=date.fromisoformat(until);orders=orders.filter(created_at__date__lte=until)
            if since and until and since>until:raise ValueError()
        except (ValueError,TypeError):raise ValidationError({"date":"Use a valid YYYY-MM-DD range where since is not after until."})
        completed=orders.filter(status=Order.Status.DELIVERED).filter(payment_status__in=[Order.PaymentState.PAID,Order.PaymentState.PAY_ON_DELIVERY])
        totals=completed.aggregate(revenue=Sum("subtotal")-Sum("discount_amount"),order_count=Count("id"),aov=Sum("total"))
        order_count=totals["order_count"] or 0
        revenue=totals["revenue"] or Decimal("0.00")
        by_item=list(OrderLine.objects.filter(order__in=completed).values("item_name").annotate(units=Sum("quantity"),revenue=Sum(F("unit_price")*F("quantity"))).order_by("-units")[:10])
        peak=list(completed.annotate(hour=ExtractHour("created_at")).values("hour").annotate(orders=Count("id")).order_by("-orders")[:12])
        repeat=completed.values("customer_id").annotate(count=Count("id")).filter(count__gt=1).count()
        cancellations=orders.filter(status__in=[Order.Status.CANCELLED,Order.Status.REJECTED]).count()
        all_count=orders.count()
        prep=completed.aggregate(avg=Avg("estimated_prep_minutes"))["avg"]
        ratings=Review.objects.filter(restaurant_id__in=ids,is_published=True).aggregate(avg=Avg("rating"),count=Count("id"))
        coupons=list(completed.filter(applied_coupon__isnull=False).values("applied_coupon__code").annotate(orders=Count("id"),discount=Sum("discount_amount")).order_by("-orders")[:15])
        average_order_value = (totals["aov"] or Decimal("0")) / order_count if order_count else Decimal("0.00")
        payload={"range":{"since":since.isoformat() if since else None,"until":until.isoformat() if until else None},"revenue":f"{revenue:.2f}","completed_orders":order_count,"average_order_value":f"{average_order_value:.2f}","best_sellers":by_item,"peak_hours":[{"hour":x["hour"],"orders":x["orders"]} for x in peak],"repeat_customers":repeat,"cancellation_rate":round(cancellations*100/all_count,1) if all_count else 0,"average_prep_minutes":round(prep,1) if prep is not None else None,"customer_satisfaction":{"average":ratings["avg"],"reviews":ratings["count"]},"coupon_performance":coupons}
        response = Response(payload)
        if request.accepted_renderer.format == "csv":
            response["Content-Disposition"] = 'attachment; filename="foodrush-owner-analytics.csv"'
        return response

class OwnerRestaurantListView(APIView):
    permission_classes = [IsRestaurantOwner]
    def get(self, request):
        return Response(RestaurantSerializer(owned_restaurants(request.user), many=True).data)

class OwnerRestaurantDetailView(APIView):
    permission_classes = [IsRestaurantOwner]
    def get_object(self, request, pk):
        return get_object_or_404(Restaurant, pk=pk, owner=request.user, is_suspended=False)
    def get(self, request, pk):
        return Response(RestaurantSerializer(self.get_object(request, pk)).data)
    def patch(self, request, pk):
        restaurant = self.get_object(request, pk)
        allowed = {"name", "description", "address", "phone", "cuisine", "image_url", "delivery_minutes", "delivery_fee", "opening_hours", "is_open", "latitude", "longitude"}
        if set(request.data) - allowed:
            raise ValidationError({"detail":"Only business profile fields can be changed here."})
        if "opening_hours" in request.data:
            hours=request.data["opening_hours"]
            valid_days={"mon","tue","wed","thu","fri","sat","sun"}
            if not isinstance(hours,dict) or set(hours)-valid_days or any(not isinstance(v,dict) or set(v)-{"open","close","closed"} for v in hours.values()):
                raise ValidationError({"opening_hours":"Use weekday entries with open, close and closed fields."})
        if "is_open" in request.data and not isinstance(request.data["is_open"],bool):
            raise ValidationError({"is_open":"Use true or false."})
        for field, value in request.data.items():
            setattr(restaurant, field, value)
        # Demo assets are served by Vite from /images/. URLField validates only
        # absolute URLs; retain that validation for all other image references.
        excluded = ["owner"]
        if isinstance(restaurant.image_url, str) and re.fullmatch(
            r"/images/(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+\.(?:jpg|jpeg|png|webp|avif|svg)",
            restaurant.image_url,
        ):
            excluded.append("image_url")
        try:
            restaurant.full_clean(exclude=excluded)
        except ModelValidationError as exc:
            raise ValidationError(exc.message_dict)
        restaurant.save()
        return Response(RestaurantSerializer(restaurant).data)

class OwnerCategoryListView(APIView):
    permission_classes = [IsRestaurantOwner]
    def get(self, request, restaurant_id):
        restaurant = get_object_or_404(owned_restaurants(request.user), pk=restaurant_id)
        return Response(list(restaurant.categories.values("id", "name", "sort_order", "is_active")))
    def post(self, request, restaurant_id):
        restaurant = get_object_or_404(owned_restaurants(request.user), pk=restaurant_id)
        name = str(request.data.get("name", "")).strip()
        if not name or len(name) > 100:
            raise ValidationError({"name":"Enter a category name up to 100 characters."})
        sort_order=request.data.get("sort_order",0)
        if not isinstance(sort_order,int) or sort_order<0 or sort_order>999:
            raise ValidationError({"sort_order":"Use a whole number between 0 and 999."})
        category, created = MenuCategory.objects.get_or_create(restaurant=restaurant, name=name, defaults={"sort_order":sort_order})
        if not created:
            raise ValidationError({"name":"This category already exists."})
        return Response({"id":category.id,"name":category.name,"sort_order":category.sort_order},status=status.HTTP_201_CREATED)

class OwnerCategoryDetailView(APIView):
    permission_classes = [IsRestaurantOwner]
    def get_category(self, request, pk):
        return get_object_or_404(MenuCategory.objects.select_related("restaurant"), pk=pk, restaurant__owner=request.user, restaurant__is_suspended=False)
    def patch(self, request, pk):
        category = self.get_category(request, pk)
        if "name" in request.data:
            category.name = str(request.data["name"]).strip()
        if "sort_order" in request.data:
            category.sort_order = request.data["sort_order"]
        if "is_active" in request.data:
            if not isinstance(request.data["is_active"],bool): raise ValidationError({"is_active":"Use true or false."})
            category.is_active=request.data["is_active"]
        if not isinstance(category.sort_order,int) or not category.name or len(category.name)>100 or category.sort_order<0 or category.sort_order>999:
            raise ValidationError({"category":"Invalid category fields."})
        category.save(update_fields=["name","sort_order","is_active"])
        if not category.is_active: category.items.update(is_available=False)
        return Response({"id":category.id,"name":category.name,"sort_order":category.sort_order,"is_active":category.is_active})
    def delete(self, request, pk):
        category=self.get_category(request,pk)
        category.is_active=False
        category.save(update_fields=["is_active"])
        category.items.update(is_available=False)
        return Response(status=status.HTTP_204_NO_CONTENT)

class OwnerMenuItemListView(APIView):
    permission_classes = [IsRestaurantOwner]
    def get(self, request):
        restaurant_id=request.query_params.get("restaurant_id")
        restaurant=get_object_or_404(owned_restaurants(request.user),pk=restaurant_id)
        items=MenuItem.objects.filter(category__restaurant=restaurant).select_related("category").order_by("category__sort_order","category__name","name")
        return Response([menu_item_payload(item) for item in items])
    def post(self, request):
        category = get_object_or_404(MenuCategory, pk=request.data.get("category_id"), restaurant__owner=request.user, restaurant__is_suspended=False, is_active=True)
        name = str(request.data.get("name", "")).strip()
        description = str(request.data.get("description", ""))
        price = request.data.get("price")
        discount = request.data.get("discount_price")
        try:
            amount = menu_price(price); discounted = menu_price(discount) if discount not in (None, "") else None
        except Exception:
            raise ValidationError({"price":"Enter valid decimal prices."})
        if not name or len(name)>140 or amount<=0 or (discounted is not None and (discounted<=0 or discounted>=amount)):
            raise ValidationError({"item":"Name, price or discount is invalid."})
        vegetarian=request.data.get("is_vegetarian",False); available=request.data.get("is_available",True)
        if not isinstance(vegetarian,bool) or not isinstance(available,bool): raise ValidationError({"item":"Diet and availability values must be true or false."})
        tags=request.data.get("dietary_tags",[]);stock=request.data.get("stock_quantity")
        if not isinstance(tags,list) or len(tags)>15 or any(not isinstance(tag,str) or len(tag)>40 for tag in tags):raise ValidationError({"dietary_tags":"Use up to 15 restaurant-provided tags."})
        if stock is not None and (not isinstance(stock,int) or stock<0):raise ValidationError({"stock_quantity":"Use a non-negative integer or null."})
        times={}
        for field in ("available_from","available_until"):
            raw=request.data.get(field);times[field]=parse_time(raw) if raw else None
            if raw and times[field] is None:raise ValidationError({field:"Use 24-hour HH:MM time."})
        item = MenuItem.objects.create(category=category,name=name,description=description,price=amount,discount_price=discounted,image_url=str(request.data.get("image_url","")),is_vegetarian=vegetarian,is_available=available,dietary_tags=tags,stock_quantity=stock,**times)
        return Response(menu_item_payload(item),status=status.HTTP_201_CREATED)

def menu_item_payload(item):
    return {"id":item.id,"category_id":item.category_id,"category":item.category.name,"name":item.name,"description":item.description,"price":str(item.price),"discount_price":str(item.discount_price) if item.discount_price is not None else None,"effective_price":str(item.effective_price),"is_vegetarian":item.is_vegetarian,"dietary_tags":item.dietary_tags,"stock_quantity":item.stock_quantity,"available_from":item.available_from,"available_until":item.available_until,"is_available":item.is_available,"image_url":item.image_url,"option_groups":[]}

class OwnerMenuItemDetailView(APIView):
    permission_classes = [IsRestaurantOwner]
    def get_item(self, request, pk):
        return get_object_or_404(MenuItem.objects.select_related("category__restaurant"),pk=pk,category__restaurant__owner=request.user,category__restaurant__is_suspended=False)
    def patch(self, request, pk):
        item=self.get_item(request,pk)
        allowed={"name","description","price","discount_price","image_url","is_vegetarian","is_available","dietary_tags","stock_quantity","available_from","available_until"}
        if set(request.data)-allowed:
            raise ValidationError({"detail":"Unsupported menu item field."})
        try:
            if "price" in request.data: item.price=menu_price(request.data["price"])
            if "discount_price" in request.data: item.discount_price=menu_price(request.data["discount_price"]) if request.data["discount_price"] not in (None,"") else None
        except Exception:
            raise ValidationError({"price":"Enter valid decimal prices."})
        if item.price<=0 or (item.discount_price is not None and (item.discount_price<=0 or item.discount_price>=item.price)):
            raise ValidationError({"price":"Discount must be positive and lower than regular price."})
        if "name" in request.data and (not str(request.data["name"]).strip() or len(str(request.data["name"]))>140):raise ValidationError({"name":"Name is required and must be at most 140 characters."})
        if "description" in request.data and len(str(request.data["description"]))>2000:raise ValidationError({"description":"Description cannot exceed 2000 characters."})
        for field,value in request.data.items():
            if field in {"is_vegetarian","is_available"} and not isinstance(value,bool): raise ValidationError({field:"Use true or false."})
            if field=="stock_quantity" and value is not None and (not isinstance(value,int) or value<0):raise ValidationError({field:"Use a non-negative integer or null for untracked stock."})
            if field=="dietary_tags" and (not isinstance(value,list) or len(value)>15 or any(not isinstance(tag,str) or len(tag)>40 for tag in value)):raise ValidationError({field:"Use up to 15 restaurant-provided tags."})
            if field in {"available_from","available_until"}:
                parsed=parse_time(value) if value else None
                if value and parsed is None:raise ValidationError({field:"Use 24-hour HH:MM time."})
                setattr(item,field,parsed)
            elif field not in {"price","discount_price"}: setattr(item,field,value)
        item.save()
        return Response(menu_item_payload(item))
    def delete(self, request, pk):
        item=self.get_item(request,pk)
        item.is_available=False
        item.save(update_fields=["is_available","updated_at"])
        return Response(status=status.HTTP_204_NO_CONTENT)

class OwnerOrderListView(APIView):
    permission_classes=[IsRestaurantOwner]
    def get(self,request):
        orders=Order.objects.filter(restaurant__owner=request.user,restaurant__is_suspended=False).select_related("restaurant","customer").prefetch_related("lines","status_history")
        state=request.query_params.get("status")
        if state: orders=orders.filter(status=state)
        return Response([{**{"id":o.id,"restaurant":o.restaurant.name,"customer":o.customer.username,"status":o.status,"total":str(o.total),"created_at":o.created_at,"estimated_prep_minutes":o.estimated_prep_minutes,"delivery_address":o.delivery_address},"lines":[{"item_name":l.item_name,"quantity":l.quantity,"unit_price":str(l.unit_price),"options":l.options_snapshot} for l in o.lines.all()]} for o in orders[:100]])

class OwnerOrderTransitionView(APIView):
    permission_classes=[IsRestaurantOwner]
    def post(self,request,pk):
        with transaction.atomic():
            order=get_object_or_404(Order.objects.select_for_update().select_related("restaurant"),pk=pk,restaurant__owner=request.user,restaurant__is_suspended=False)
            action=str(request.data.get("action",""))
            previous=order.status
            transitions={"accept":(Order.Status.PLACED,Order.Status.ACCEPTED),"reject":(Order.Status.PLACED,Order.Status.REJECTED),"prepare":((Order.Status.ACCEPTED,Order.Status.CONFIRMED),Order.Status.PREPARING),"ready":(Order.Status.PREPARING,Order.Status.READY_FOR_PICKUP)}
            allowed_previous=transitions.get(action)
            valid_current=previous in allowed_previous[0] if action=="prepare" and allowed_previous else bool(allowed_previous and previous==allowed_previous[0])
            if action not in transitions or not valid_current:
                raise ValidationError({"status":"This order action is not valid for its current status."})
            if action=="accept" and order.payment_method==Order.PaymentMethod.ONLINE and order.payment_status!=Order.PaymentState.PAID:
                raise ValidationError({"payment":"The customer must complete online payment before the restaurant accepts this order."})
            if action=="reject" and order.payment_status==Order.PaymentState.PAID:
                raise ValidationError({"payment":"A paid online order requires payment support review before rejection."})
            if action=="ready":
                prep=order.estimated_prep_minutes
            else:
                prep=request.data.get("estimated_prep_minutes",order.estimated_prep_minutes)
                if not isinstance(prep,int) or prep<5 or prep>180:
                    raise ValidationError({"estimated_prep_minutes":"Use a value between 5 and 180 minutes."})
                order.estimated_prep_minutes=prep
            order.status=transitions[action][1]
            if action=="accept":
                order.estimated_delivery_at=timezone.now()+timedelta(minutes=prep+order.restaurant.delivery_minutes)
            order.save(update_fields=["status","estimated_prep_minutes","estimated_delivery_at","updated_at"])
            OrderStatusHistory.objects.create(order=order,previous_status=previous,status=order.status,changed_by=request.user,note=action)
            if action=="reject":
                from apps.coupons.models import CouponRedemption
                CouponRedemption.objects.filter(order=order).delete()
            if action=="ready":
                profile=find_available_partner(order)
                if profile:
                    order.delivery_partner=profile.user
                    order.save(update_fields=["delivery_partner","updated_at"])
                    assignment,created=DeliveryAssignment.objects.get_or_create(order=order,defaults={"partner":profile.user})
                    previous_partner=None
                    if not created:
                        previous_partner=assignment.partner
                        assignment.partner=profile.user;assignment.status=DeliveryAssignment.Status.OFFERED;assignment.earnings=0;assignment.completed_at=None
                        assignment.save(update_fields=["partner","status","earnings","completed_at"])
                    DeliveryAssignmentHistory.objects.create(assignment=assignment,previous_partner=previous_partner,partner=profile.user,action="assigned" if created else "reassigned",changed_by=request.user)
                    from apps.notifications.services import create_notification
                    create_notification(profile.user,"delivery.assigned","New delivery assignment",f"Order #{order.pk} is ready for pickup at {order.restaurant.name}.","/partner",f"assignment:{assignment.pk}:offered")
            schedule_order_update(order.pk)
        return Response({"id":order.id,"status":order.status,"estimated_prep_minutes":order.estimated_prep_minutes,"delivery_partner_id":order.delivery_partner_id})
