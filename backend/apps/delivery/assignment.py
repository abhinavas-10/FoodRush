from math import radians, sin, cos, asin, sqrt
from .models import DeliveryAssignment, DeliveryPartnerProfile

ACTIVE_ASSIGNMENTS=[DeliveryAssignment.Status.OFFERED,DeliveryAssignment.Status.ACCEPTED,DeliveryAssignment.Status.PICKED_UP]

def find_available_partner(order, exclude=()):
    profiles=list(DeliveryPartnerProfile.objects.select_for_update().filter(is_approved=True,is_online=True,user__is_active=True,user__role__in=["delivery_partner","partner"]).exclude(user_id__in=exclude).select_related("user").order_by("created_at"))
    if not profiles:return None
    busy=set(DeliveryAssignment.objects.filter(partner_id__in=[p.user_id for p in profiles],status__in=ACTIVE_ASSIGNMENTS).exclude(order_id=order.pk).values_list("partner_id",flat=True))
    available=[p for p in profiles if p.user_id not in busy]
    if not available:return None
    if order.restaurant.latitude is None or order.restaurant.longitude is None:return available[0]
    origin=(float(order.restaurant.latitude),float(order.restaurant.longitude))
    def distance(profile):
        if profile.latitude is None or profile.longitude is None:return float("inf")
        lat1,lon1,lat2,lon2=map(radians,(*origin,float(profile.latitude),float(profile.longitude)))
        dlat=lat2-lat1;dlon=lon2-lon1
        value=sin(dlat/2)**2+cos(lat1)*cos(lat2)*sin(dlon/2)**2
        return 6371*2*asin(sqrt(value))
    return min(available,key=distance)
