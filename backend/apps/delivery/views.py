from decimal import Decimal
from datetime import timedelta
from django.conf import settings
from django.db import transaction
from django.db.models import Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from apps.cart.permissions import IsDeliveryPartner
from apps.orders.models import Order, OrderStatusHistory
from .models import DeliveryAssignment, DeliveryAssignmentHistory, DeliveryPartnerProfile
from .serializers import DeliveryPartnerProfileSerializer
from apps.orders.events import schedule_order_update
from .assignment import find_available_partner

def coordinate(value,name,minimum,maximum):
    try: result=Decimal(str(value))
    except Exception: raise ValidationError({name:"Enter a valid coordinate."})
    if not result.is_finite() or result<minimum or result>maximum: raise ValidationError({name:"Coordinate is outside the valid range."})
    return result

class PartnerProfileView(APIView):
    permission_classes=[IsDeliveryPartner]
    def get_profile(self,user,require_approved=True):
        profile=get_object_or_404(DeliveryPartnerProfile,user=user)
        if require_approved and not profile.is_approved:
            raise ValidationError({"detail":"Your delivery profile is awaiting approval."})
        return profile
    def get(self,request):
        return Response(DeliveryPartnerProfileSerializer(self.get_profile(request.user,False)).data)
    def patch(self,request):
        profile=self.get_profile(request.user)
        allowed={"phone","vehicle_type","vehicle_number","is_online"}
        if set(request.data)-allowed:
            raise ValidationError({"detail":"Unsupported partner profile field."})
        if "is_online" in request.data and not isinstance(request.data["is_online"],bool):
            raise ValidationError({"is_online":"Use true or false."})
        for field,value in request.data.items(): setattr(profile,field,value)
        profile.save()
        return Response(DeliveryPartnerProfileSerializer(profile).data)

class PartnerLocationView(APIView):
    permission_classes=[IsDeliveryPartner]
    throttle_classes=[ScopedRateThrottle]
    throttle_scope="location"
    def patch(self,request):
        with transaction.atomic():
            profile=get_object_or_404(DeliveryPartnerProfile.objects.select_for_update(),user=request.user,is_approved=True)
            if request.data.get("share") is False:
                active_order_ids=list(Order.objects.filter(delivery_partner=request.user,status__in=[Order.Status.PICKED_UP,Order.Status.OUT_FOR_DELIVERY]).values_list("id",flat=True))
                profile.is_location_sharing=False; profile.latitude=None; profile.longitude=None; profile.location_is_simulated=False;profile.location_updated_at=None
                profile.save(update_fields=["is_location_sharing","latitude","longitude","location_is_simulated","location_updated_at"])
                for order_id in active_order_ids:schedule_order_update(order_id,"location")
                return Response({"is_location_sharing":False})
            if request.data.get("consent") is not True: raise ValidationError({"consent":"Explicit browser location consent is required."})
            active_order_ids=list(Order.objects.filter(delivery_partner=request.user,status__in=[Order.Status.PICKED_UP,Order.Status.OUT_FOR_DELIVERY]).values_list("id",flat=True))
            if not active_order_ids:raise ValidationError({"status":"Location sharing is available only during an active delivery."})
            lat=coordinate(request.data.get("latitude"),"latitude",Decimal("-90"),Decimal("90")); lon=coordinate(request.data.get("longitude"),"longitude",Decimal("-180"),Decimal("180"))
            profile.is_location_sharing=True; profile.latitude=lat; profile.longitude=lon; profile.location_is_simulated=False;profile.location_updated_at=timezone.now()
            profile.save(update_fields=["is_location_sharing","latitude","longitude","location_is_simulated","location_updated_at"])
            for order_id in active_order_ids:
                schedule_order_update(order_id,"location")
            return Response({"is_location_sharing":True,"latitude":str(lat),"longitude":str(lon),"simulated":False})

class SimulateDeliveryLocationView(APIView):
    permission_classes=[IsDeliveryPartner]
    throttle_classes=[ScopedRateThrottle]
    throttle_scope="location"
    def post(self,request,assignment_id):
        if not settings.DEBUG: raise ValidationError({"detail":"Delivery simulation is only available in development."})
        try: step=int(request.data.get("step"))
        except (TypeError,ValueError): raise ValidationError({"step":"Choose an integer from 0 to 20."})
        if step<0 or step>20: raise ValidationError({"step":"Choose an integer from 0 to 20."})
        with transaction.atomic():
            assignment=get_object_or_404(DeliveryAssignment.objects.select_for_update().select_related("order__restaurant"),pk=assignment_id,partner=request.user)
            order=Order.objects.select_for_update().get(pk=assignment.order_id)
            if order.status not in {Order.Status.PICKED_UP,Order.Status.OUT_FOR_DELIVERY}: raise ValidationError({"status":"Location simulation is available after pickup."})
            points=(order.restaurant.latitude,order.restaurant.longitude,order.delivery_latitude,order.delivery_longitude)
            if any(point is None for point in points): raise ValidationError({"location":"Set restaurant and customer map locations before simulating."})
            ratio=Decimal(step)/Decimal(20)
            lat=points[0]+(points[2]-points[0])*ratio; lon=points[1]+(points[3]-points[1])*ratio
            profile=get_object_or_404(DeliveryPartnerProfile.objects.select_for_update(),user=request.user)
            profile.latitude=lat; profile.longitude=lon; profile.is_location_sharing=True; profile.location_is_simulated=True;profile.location_updated_at=timezone.now()
            profile.save(update_fields=["latitude","longitude","is_location_sharing","location_is_simulated","location_updated_at"])
            schedule_order_update(order.pk,"location.simulated")
        return Response({"latitude":str(lat),"longitude":str(lon),"step":step,"simulated":True})

class PartnerAssignmentsView(APIView):
    permission_classes=[IsDeliveryPartner]
    def get(self,request):
        profile=get_object_or_404(DeliveryPartnerProfile,user=request.user,is_approved=True)
        assignments=DeliveryAssignment.objects.filter(partner=request.user).select_related("order","order__restaurant","order__customer").order_by("-assigned_at")[:100]
        today=timezone.localdate()
        first_month=today.replace(day=1)
        completed=DeliveryAssignment.objects.filter(partner=request.user,status=DeliveryAssignment.Status.DELIVERED)
        earnings={"today":str(completed.filter(completed_at__date=today).aggregate(total=Sum("earnings"))["total"] or Decimal("0.00")),"month":str(completed.filter(completed_at__date__gte=first_month).aggregate(total=Sum("earnings"))["total"] or Decimal("0.00"))}
        return Response({"online":profile.is_online,"simulation_enabled":settings.DEBUG,"location_sharing":profile.is_location_sharing,"earnings":earnings,"assignments":[{"id":a.id,"order_id":a.order_id,"status":a.status,"order_status":a.order.status,"earnings":str(a.earnings),"restaurant":a.order.restaurant.name,"pickup_address":a.order.restaurant.address,"delivery_address":a.order.delivery_address,"customer":a.order.customer.username,"total":str(a.order.total),"created_at":a.assigned_at} for a in assignments]})

class PartnerAssignmentActionView(APIView):
    permission_classes=[IsDeliveryPartner]
    actions={"accept":(DeliveryAssignment.Status.OFFERED,DeliveryAssignment.Status.ACCEPTED),"pickup":(DeliveryAssignment.Status.ACCEPTED,DeliveryAssignment.Status.PICKED_UP),"out_for_delivery":(DeliveryAssignment.Status.PICKED_UP,DeliveryAssignment.Status.PICKED_UP),"delivered":(DeliveryAssignment.Status.PICKED_UP,DeliveryAssignment.Status.DELIVERED),"decline":(DeliveryAssignment.Status.OFFERED,DeliveryAssignment.Status.DECLINED)}
    def post(self,request,assignment_id):
        action=str(request.data.get("action",""))
        if action not in self.actions: raise ValidationError({"action":"Unknown delivery action."})
        with transaction.atomic():
            assignment=get_object_or_404(DeliveryAssignment.objects.select_for_update().select_related("order"),pk=assignment_id,partner=request.user)
            expected,next_assignment=self.actions[action]
            if assignment.status!=expected: raise ValidationError({"status":"This delivery action is not valid now."})
            order=Order.objects.select_for_update().get(pk=assignment.order_id)
            previous=order.status
            if action=="accept":
                if order.status!=Order.Status.READY_FOR_PICKUP: raise ValidationError({"status":"This order is not ready for pickup."})
                assignment.status=next_assignment
                DeliveryAssignmentHistory.objects.create(assignment=assignment,partner=request.user,action="accepted",changed_by=request.user)
            elif action=="decline":
                assignment.status=next_assignment
                DeliveryAssignmentHistory.objects.create(assignment=assignment,partner=request.user,action="declined",changed_by=request.user)
                profile=find_available_partner(order,exclude=[request.user.pk])
                if profile:
                    assignment.partner=profile.user; assignment.status=DeliveryAssignment.Status.OFFERED
                    DeliveryAssignmentHistory.objects.create(assignment=assignment,previous_partner=request.user,partner=profile.user,action="reassigned",changed_by=request.user)
                    order.delivery_partner=profile.user
                    from apps.notifications.services import create_notification
                    create_notification(profile.user,"delivery.assigned","New delivery assignment",f"Order #{order.pk} is ready for pickup at {order.restaurant.name}.","/partner",f"assignment:{assignment.pk}:reassigned:{profile.user_id}")
                else: order.delivery_partner=None
                order.save(update_fields=["delivery_partner","updated_at"])
            elif action=="pickup":
                if order.status!=Order.Status.READY_FOR_PICKUP: raise ValidationError({"status":"This order is not ready for pickup."})
                assignment.status=next_assignment; order.status=Order.Status.PICKED_UP
                DeliveryAssignmentHistory.objects.create(assignment=assignment,partner=request.user,action="picked_up",changed_by=request.user)
            elif action=="out_for_delivery":
                if order.status!=Order.Status.PICKED_UP: raise ValidationError({"status":"Confirm pickup before leaving for delivery."})
                order.status=Order.Status.OUT_FOR_DELIVERY
            elif action=="delivered":
                if order.status!=Order.Status.OUT_FOR_DELIVERY: raise ValidationError({"status":"The order must be out for delivery first."})
                order.status=Order.Status.DELIVERED; assignment.status=next_assignment; assignment.completed_at=timezone.now()
                assignment.earnings=(order.delivery_fee*Decimal("0.80")).quantize(Decimal("0.01"))
                DeliveryAssignmentHistory.objects.create(assignment=assignment,partner=request.user,action="delivered",changed_by=request.user)
            if order.status!=previous:
                order.save(update_fields=["status","updated_at"])
                OrderStatusHistory.objects.create(order=order,previous_status=previous,status=order.status,changed_by=request.user,note=action.replace("_"," "))
                if action=="pickup": order.estimated_delivery_at=timezone.now()+timedelta(minutes=order.restaurant.delivery_minutes); order.save(update_fields=["estimated_delivery_at","updated_at"])
                if action=="delivered" and not Order.objects.filter(delivery_partner=request.user,status__in=[Order.Status.PICKED_UP,Order.Status.OUT_FOR_DELIVERY]).exclude(pk=order.pk).exists():
                    profile=DeliveryPartnerProfile.objects.select_for_update().get(user=request.user)
                    profile.is_location_sharing=False;profile.latitude=None;profile.longitude=None;profile.location_is_simulated=False;profile.location_updated_at=None
                    profile.save(update_fields=["is_location_sharing","latitude","longitude","location_is_simulated","location_updated_at"])
            if action in {"accept","decline"}:
                schedule_order_update(order.pk,"assignment")
            if order.status!=previous:
                schedule_order_update(order.pk)
            assignment.save()
        return Response({"assignment_id":assignment.id,"assignment_status":assignment.status,"order_id":order.id,"order_status":order.status,"earnings":str(assignment.earnings)})
