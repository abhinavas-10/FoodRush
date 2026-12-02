from decimal import Decimal
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Count, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone
from datetime import timedelta
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.cart.permissions import IsPlatformAdmin
from apps.delivery.models import DeliveryAssignment, DeliveryAssignmentHistory, DeliveryPartnerProfile
from apps.orders.events import schedule_order_update
from apps.menu.models import MenuCategory
from apps.restaurants.models import Restaurant
from .models import AdminActivity, Order, PlatformSetting

User=get_user_model()
class AdminPage(PageNumberPagination):
    page_size=20
    page_size_query_param="page_size"
    max_page_size=100

def log_action(actor,action,obj,detail=""):
    AdminActivity.objects.create(actor=actor,action=action,object_type=obj.__class__.__name__,object_id=str(obj.pk),detail=detail[:240])

class AdminSummaryView(APIView):
    permission_classes=[IsPlatformAdmin]
    def get(self,request):
        delivered=Order.objects.filter(status=Order.Status.DELIVERED)
        financial=delivered.filter(payment_status__in=[Order.PaymentState.PAID,Order.PaymentState.PAY_ON_DELIVERY])
        totals=financial.aggregate(subtotal=Sum("subtotal"),discount=Sum("discount_amount"))
        gross=(totals["subtotal"] or Decimal("0.00"))-(totals["discount"] or Decimal("0.00"))
        setting=PlatformSetting.objects.filter(pk=1).first()
        rate=setting.commission_rate if setting else Decimal("10.00")
        commissions=(gross*rate/Decimal("100")).quantize(Decimal("0.01"))
        orders_by_status=list(Order.objects.values("status").annotate(count=Count("id")).order_by("status"))
        today=timezone.localdate(); week=today-timedelta(days=today.weekday()); month=today.replace(day=1)
        def net_sales(queryset):
            result=queryset.aggregate(subtotal=Sum("subtotal"),discount=Sum("discount_amount"))
            return (result["subtotal"] or Decimal("0.00"))-(result["discount"] or Decimal("0.00"))
        sales={"today":str(net_sales(financial.filter(created_at__date=today))),"week":str(net_sales(financial.filter(created_at__date__gte=week))),"month":str(net_sales(financial.filter(created_at__date__gte=month)))}
        popular_cuisines=list(financial.values("restaurant__cuisine").annotate(orders=Count("id")).order_by("-orders")[:8])
        eligible_count=financial.count()
        online=Order.objects.filter(payment_method=Order.PaymentMethod.ONLINE).exclude(status__in=[Order.Status.CANCELLED,Order.Status.REJECTED])
        retained=financial.values("customer_id").annotate(n=Count("id")).filter(n__gt=1).count()
        trends=list(Order.objects.filter(created_at__date__gte=today-timedelta(days=29)).annotate(day=TruncDate("created_at")).values("day").annotate(orders=Count("id")).order_by("day"))
        restaurant_performance=list(financial.values("restaurant_id","restaurant__name","restaurant__cuisine").annotate(orders=Count("id"),gmv=Sum("subtotal")-Sum("discount_amount")).order_by("-gmv")[:8])
        from apps.coupons.models import CouponRedemption
        coupon_performance=list(CouponRedemption.objects.filter(order__status=Order.Status.DELIVERED,order__payment_status__in=[Order.PaymentState.PAID,Order.PaymentState.PAY_ON_DELIVERY]).values("coupon__code").annotate(redemptions=Count("id"),discount=Sum("discount_amount")).order_by("-redemptions")[:10])
        online_delivered=online.count()
        online_paid=online.filter(payment_status=Order.PaymentState.PAID).count()
        denominator=Order.objects.exclude(status__in=[Order.Status.CANCELLED,Order.Status.REJECTED]).count()
        completion_rate=round(delivered.count()*100/denominator,1) if denominator else 0
        return Response({"users":User.objects.count(),"active_users_30d":User.objects.filter(last_login__date__gte=today-timedelta(days=30)).count(),"new_customers_30d":User.objects.filter(role=User.Role.CUSTOMER,date_joined__date__gte=today-timedelta(days=30)).count(),"restaurants":Restaurant.objects.count(),"published_restaurants":Restaurant.objects.filter(is_published=True,is_suspended=False).count(),"delivery_partners":DeliveryPartnerProfile.objects.count(),"approved_partners":DeliveryPartnerProfile.objects.filter(is_approved=True).count(),"orders":Order.objects.count(),"delivered_orders":delivered.count(),"gross_sales":str(gross),"gross_merchandise_value":str(gross),"platform_revenue":str(commissions),"average_order_value":str((gross/eligible_count).quantize(Decimal("0.01")) if eligible_count else Decimal("0.00")),"delivery_completion_rate":completion_rate,"payment_success_rate":round(online_paid*100/online_delivered,1) if online_delivered else None,"customer_retention_rate":round(retained*100/financial.values("customer_id").distinct().count(),1) if financial.values("customer_id").distinct().exists() else 0,"sales":sales,"popular_cuisines":popular_cuisines,"restaurant_performance":restaurant_performance,"coupon_performance":coupon_performance,"order_volume_trend":[{"date":x["day"].isoformat(),"orders":x["orders"]} for x in trends],"orders_by_status":orders_by_status})

class AdminUsersView(APIView):
    permission_classes=[IsPlatformAdmin]
    def get(self,request):
        queryset=User.objects.select_related("delivery_profile").all().order_by("id")
        search=request.query_params.get("search","").strip()
        role=request.query_params.get("role")
        if search: queryset=queryset.filter(email__icontains=search)|queryset.filter(username__icontains=search)
        if role: queryset=queryset.filter(role=role)
        paginator=AdminPage(); page=paginator.paginate_queryset(queryset,request)
        return paginator.get_paginated_response([{"id":u.id,"username":u.username,"email":u.email,"role":u.role,"is_active":u.is_active,"partner_approved":getattr(getattr(u,"delivery_profile",None),"is_approved",None),"date_joined":u.date_joined} for u in page])
    def patch(self,request,pk=None):
        user=get_object_or_404(User,pk=pk)
        if "is_approved" in request.data and not isinstance(request.data["is_approved"],bool): raise ValidationError({"is_approved":"Use true or false."})
        requested_role=request.data.get("role",user.role)
        if "is_approved" in request.data and not hasattr(user,"delivery_profile") and requested_role not in {User.Role.PARTNER,User.Role.LEGACY_PARTNER}:
            raise ValidationError({"is_approved":"Only delivery partner accounts can be approved."})
        if "role" in request.data:
            allowed={choice[0] for choice in User.Role.choices}
            if request.data["role"] not in allowed: raise ValidationError({"role":"Unknown account role."})
            user.role=request.data["role"]
            if user.role in {User.Role.PARTNER,User.Role.LEGACY_PARTNER}:
                DeliveryPartnerProfile.objects.get_or_create(user=user)
        if "is_active" in request.data:
            if not isinstance(request.data["is_active"],bool): raise ValidationError({"is_active":"Use true or false."})
            if user.pk==request.user.pk and not request.data["is_active"]: raise ValidationError({"is_active":"You cannot deactivate your own admin account."})
            user.is_active=request.data["is_active"]
        if "is_approved" in request.data and not hasattr(user,"delivery_profile"):
            DeliveryPartnerProfile.objects.get_or_create(user=user)
        user.save(update_fields=["role","is_active"])
        if hasattr(user,"delivery_profile") and "is_approved" in request.data:
            if not isinstance(request.data["is_approved"],bool): raise ValidationError({"is_approved":"Use true or false."})
            user.delivery_profile.is_approved=request.data["is_approved"]
            user.delivery_profile.save(update_fields=["is_approved"])
        log_action(request.user,"user.updated",user,f"role={user.role}; active={user.is_active}")
        return Response({"id":user.id,"username":user.username,"email":user.email,"role":user.role,"is_active":user.is_active,"partner_approved":getattr(getattr(user,"delivery_profile",None),"is_approved",None)})

class AdminRestaurantsView(APIView):
    permission_classes=[IsPlatformAdmin]
    def get(self,request):
        qs=Restaurant.objects.select_related("owner").order_by("name")
        search=request.query_params.get("search","").strip()
        if search: qs=qs.filter(name__icontains=search)
        paginator=AdminPage(); page=paginator.paginate_queryset(qs,request)
        return paginator.get_paginated_response([{"id":r.id,"name":r.name,"slug":r.slug,"owner":r.owner.username if r.owner else None,"is_published":r.is_published,"is_open":r.is_open,"is_suspended":r.is_suspended,"cuisine":r.cuisine} for r in page])
    def post(self,request):
        owner=get_object_or_404(User,pk=request.data.get("owner_id"),role__in=[User.Role.OWNER,User.Role.LEGACY_OWNER])
        fields={key:request.data.get(key) for key in ["name","slug","description","address","cuisine","image_url"]}
        if not all(fields.values()): raise ValidationError({"restaurant":"Name, slug, address, cuisine and image URL are required."})
        restaurant=Restaurant.objects.create(**fields,owner=owner,is_published=False,is_open=False)
        log_action(request.user,"restaurant.created",restaurant,"Awaiting approval")
        return Response({"id":restaurant.id,"name":restaurant.name,"slug":restaurant.slug,"is_published":restaurant.is_published},status=status.HTTP_201_CREATED)
    def patch(self,request,pk=None):
        restaurant=get_object_or_404(Restaurant,pk=pk)
        for field in ("is_published","is_suspended"):
            if field in request.data:
                if not isinstance(request.data[field],bool): raise ValidationError({field:"Use true or false."})
                setattr(restaurant,field,request.data[field])
        restaurant.save(update_fields=["is_published","is_suspended","updated_at"])
        log_action(request.user,"restaurant.moderated",restaurant,f"published={restaurant.is_published}; suspended={restaurant.is_suspended}")
        return Response({"id":restaurant.id,"is_published":restaurant.is_published,"is_suspended":restaurant.is_suspended})

class AdminOrdersView(APIView):
    permission_classes=[IsPlatformAdmin]
    def get(self,request):
        qs=Order.objects.select_related("restaurant","customer","delivery_partner").order_by("-created_at")
        if request.query_params.get("status"): qs=qs.filter(status=request.query_params["status"])
        if request.query_params.get("search"): qs=qs.filter(restaurant__name__icontains=request.query_params["search"])
        paginator=AdminPage(); page=paginator.paginate_queryset(qs,request)
        return paginator.get_paginated_response([{"id":o.id,"restaurant":o.restaurant.name,"customer":o.customer.username,"partner":o.delivery_partner.username if o.delivery_partner else None,"status":o.status,"total":str(o.total),"created_at":o.created_at} for o in page])

class AdminCategoriesView(APIView):
    permission_classes=[IsPlatformAdmin]
    def get(self,request):
        qs=MenuCategory.objects.select_related("restaurant").annotate(item_count=Count("items")).order_by("restaurant__name","sort_order")
        search=request.query_params.get("search","").strip()
        if search: qs=qs.filter(name__icontains=search)
        paginator=AdminPage(); page=paginator.paginate_queryset(qs,request)
        return paginator.get_paginated_response([{"id":c.id,"name":c.name,"restaurant":c.restaurant.name,"item_count":c.item_count,"is_active":c.is_active} for c in page])
    def post(self,request):
        restaurant=get_object_or_404(Restaurant,pk=request.data.get("restaurant_id"))
        name=str(request.data.get("name"," ")).strip()
        if not name or len(name)>100: raise ValidationError({"name":"Enter a category name up to 100 characters."})
        category,created=MenuCategory.objects.get_or_create(restaurant=restaurant,name=name)
        if not created: raise ValidationError({"name":"This restaurant already has that category."})
        log_action(request.user,"category.created",category,restaurant.name)
        return Response({"id":category.id,"name":category.name,"restaurant":restaurant.name},status=201)
    def patch(self,request,pk=None):
        category=get_object_or_404(MenuCategory,pk=pk)
        if "name" in request.data:
            name=str(request.data["name"]).strip()
            if not name or len(name)>100: raise ValidationError({"name":"Enter a category name up to 100 characters."})
            category.name=name
        if "is_active" in request.data:
            if not isinstance(request.data["is_active"],bool): raise ValidationError({"is_active":"Use true or false."})
            category.is_active=request.data["is_active"]
            if not category.is_active: category.items.update(is_available=False)
        category.save()
        log_action(request.user,"category.updated",category,category.name)
        return Response({"id":category.id,"name":category.name,"is_active":category.is_active})

class AdminCommissionView(APIView):
    permission_classes=[IsPlatformAdmin]
    def get(self,request):
        setting,_=PlatformSetting.objects.get_or_create(pk=1)
        return Response({"commission_rate":str(setting.commission_rate)})
    def put(self,request):
        try: rate=Decimal(str(request.data.get("commission_rate")))
        except Exception: raise ValidationError({"commission_rate":"Enter a number from 0 to 50."})
        if rate<0 or rate>50: raise ValidationError({"commission_rate":"Enter a number from 0 to 50."})
        setting,_=PlatformSetting.objects.get_or_create(pk=1)
        setting.commission_rate=rate; setting.updated_by=request.user; setting.save()
        log_action(request.user,"commission.updated",setting,f"rate={rate}")
        return Response({"commission_rate":str(setting.commission_rate)})

class AdminActivityView(APIView):
    permission_classes=[IsPlatformAdmin]
    def get(self,request):
        qs=AdminActivity.objects.select_related("actor")
        paginator=AdminPage(); page=paginator.paginate_queryset(qs,request)
        return paginator.get_paginated_response([{"id":a.id,"actor":a.actor.username if a.actor else "System","action":a.action,"object_type":a.object_type,"object_id":a.object_id,"detail":a.detail,"created_at":a.created_at} for a in page])

class AdminAssignDeliveryView(APIView):
    permission_classes=[IsPlatformAdmin]
    def post(self,request,order_id):
        with transaction.atomic():
            order=get_object_or_404(Order.objects.select_for_update(),pk=order_id)
            partner=get_object_or_404(User,pk=request.data.get("partner_id"),delivery_profile__is_approved=True,delivery_profile__is_online=True,role__in=[User.Role.PARTNER,User.Role.LEGACY_PARTNER])
            if order.status!=Order.Status.READY_FOR_PICKUP: raise ValidationError({"status":"Only ready orders can be assigned."})
            if DeliveryAssignment.objects.filter(order=order).exclude(status=DeliveryAssignment.Status.DECLINED).exists(): raise ValidationError({"assignment":"This order already has a delivery assignment."})
            DeliveryPartnerProfile.objects.select_for_update().get(user=partner)
            if DeliveryAssignment.objects.filter(partner=partner,status__in=[DeliveryAssignment.Status.OFFERED,DeliveryAssignment.Status.ACCEPTED,DeliveryAssignment.Status.PICKED_UP]).exclude(order=order).exists(): raise ValidationError({"partner":"This partner already has an active delivery."})
            assignment,created=DeliveryAssignment.objects.get_or_create(order=order,defaults={"partner":partner})
            if not created:
                previous_partner=assignment.partner
                assignment.partner=partner; assignment.status=DeliveryAssignment.Status.OFFERED; assignment.earnings=0; assignment.completed_at=None; assignment.save()
            else:
                previous_partner=None
            DeliveryAssignmentHistory.objects.create(assignment=assignment,previous_partner=previous_partner,partner=partner,action="assigned" if created else "reassigned",changed_by=request.user)
            order.delivery_partner=partner; order.save(update_fields=["delivery_partner","updated_at"])
            schedule_order_update(order.pk,"assignment")
        log_action(request.user,"delivery.assigned",assignment,f"order={order.id}; partner={partner.username}")
        return Response({"assignment_id":assignment.id,"order_id":order.id,"partner":partner.username},status=201)
