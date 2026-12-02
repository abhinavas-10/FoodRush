from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Notification, NotificationPreference

def serialize(notification):
    return {"id":notification.pk,"kind":notification.kind,"title":notification.title,"body":notification.body,"link":notification.link,"is_read":notification.is_read,"created_at":notification.created_at}

class NotificationsView(APIView):
    permission_classes=[IsAuthenticated]
    def get(self,request):
        paginator=PageNumberPagination(); paginator.page_size=20; paginator.page_size_query_param="page_size"; paginator.max_page_size=50
        page=paginator.paginate_queryset(Notification.objects.filter(user=request.user),request)
        return Response({"count":paginator.page.paginator.count,"next":paginator.get_next_link(),"previous":paginator.get_previous_link(),"unread_count":Notification.objects.filter(user=request.user,is_read=False).count(),"results":[serialize(item) for item in page]})
    def patch(self,request,pk=None):
        if pk is None:
            if request.data.get("mark_all") is not True: raise ValidationError({"mark_all":"Set mark_all to true."})
            Notification.objects.filter(user=request.user,is_read=False).update(is_read=True)
            return Response({"updated":True})
        notification=get_object_or_404(Notification,user=request.user,pk=pk)
        if "is_read" not in request.data or not isinstance(request.data["is_read"],bool): raise ValidationError({"is_read":"Use true or false."})
        notification.is_read=request.data["is_read"]; notification.save(update_fields=["is_read"])
        return Response(serialize(notification))

class NotificationPreferenceView(APIView):
    permission_classes=[IsAuthenticated]
    allowed={"order.placed","order.accepted","order.preparing","order.ready_for_pickup","order.picked_up","order.out_for_delivery","order.delivered","order.cancelled","order.rejected","owner.order.placed","owner.order.cancelled","owner.delivery.assigned","payment.paid","payment.failed","payment.refunded","delivery.assigned","delivery.ready"}
    def get(self,request):
        pref,_=NotificationPreference.objects.get_or_create(user=request.user)
        return Response({"enabled_types":{kind:pref.enabled_types.get(kind,True) for kind in sorted(self.allowed)}})
    def patch(self,request):
        values=request.data.get("enabled_types")
        if not isinstance(values,dict) or set(values)-self.allowed or any(not isinstance(v,bool) for v in values.values()): raise ValidationError({"enabled_types":"Provide boolean preferences for supported notification types."})
        pref,_=NotificationPreference.objects.get_or_create(user=request.user); pref.enabled_types={**pref.enabled_types,**values}; pref.save(update_fields=["enabled_types","updated_at"])
        return Response({"enabled_types":{kind:pref.enabled_types.get(kind,True) for kind in sorted(self.allowed)}})
