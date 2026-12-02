from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db import transaction
from django.utils import timezone
from datetime import timedelta
import logging
from apps.notifications.services import create_notification
from .models import Order

logger=logging.getLogger(__name__)

def schedule_order_update(order_id, event="status"):
    transaction.on_commit(lambda: publish_order_update(order_id, event),robust=True)

def publish_order_update(order_id, event="status"):
    order = Order.objects.select_related("customer", "restaurant", "restaurant__owner", "delivery_partner").filter(pk=order_id).first()
    if order is None:
        return
    payload = {"type": "order.update", "event": event, "order_id": order.pk, "status": order.status,
        "payment_status": order.payment_status, "payment_method": order.payment_method,
        "restaurant": order.restaurant.name, "updated_at": order.updated_at.isoformat(),
        "estimated_delivery_at": order.estimated_delivery_at.isoformat() if order.estimated_delivery_at else None,
        "delivery_location": None}
    if order.delivery_partner_id:
        profile = getattr(order.delivery_partner, "delivery_profile", None)
        if profile and profile.is_location_sharing and profile.latitude is not None and profile.longitude is not None and profile.location_updated_at and timezone.now()-profile.location_updated_at<=timedelta(minutes=2):
            payload["delivery_location"] = {"latitude": str(profile.latitude), "longitude": str(profile.longitude), "simulated": event == "location.simulated"}
    layer = get_channel_layer()
    if layer:
        try:async_to_sync(layer.group_send)(f"order_{order.pk}", {"type": "order_event", "payload": payload})
        except Exception:logger.exception("Could not broadcast FoodRush order event for order %s",order.pk)
    if event == "status":
        status = order.status
        labels = {"placed":"Order placed", "accepted":"Restaurant accepted your order", "preparing":"Your food is being prepared", "ready_for_pickup":"Your food is ready for pickup", "picked_up":"Your order was picked up", "out_for_delivery":"Your order is out for delivery", "delivered":"Your order was delivered", "cancelled":"Order cancelled", "rejected":"Order rejected"}
        create_notification(order.customer, f"order.{status}", labels.get(status, "Order updated"), f"Order #{order.pk} · {labels.get(status, status)}", f"/orders/{order.pk}", f"order:{order.pk}:{status}")
        if status in {"placed", "cancelled"} and order.restaurant.owner_id:
            create_notification(order.restaurant.owner, f"owner.order.{status}", labels.get(status, "Order updated"), f"Order #{order.pk} · {labels.get(status, status)}", "/owner?tab=orders", f"owner-order:{order.pk}:{status}")
        if status == "ready_for_pickup" and order.delivery_partner_id:
            create_notification(order.delivery_partner, "delivery.ready", "Pickup is ready", f"Order #{order.pk} is ready at {order.restaurant.name}.", "/partner", f"delivery-ready:{order.pk}")
            create_notification(order.customer,"delivery.assigned","Delivery partner assigned",f"A delivery partner is assigned to order #{order.pk}.",f"/orders/{order.pk}",f"delivery-partner:{order.pk}:{order.delivery_partner_id}")
    if event == "assignment" and order.delivery_partner_id:
        create_notification(order.customer,"delivery.assigned","Delivery partner assigned",f"A delivery partner is assigned to order #{order.pk}.",f"/orders/{order.pk}",f"delivery-partner:{order.pk}:{order.delivery_partner_id}")
        if order.restaurant.owner_id:create_notification(order.restaurant.owner,"owner.delivery.assigned","Delivery partner assigned",f"A partner is assigned to order #{order.pk}.","/owner?tab=orders",f"owner-delivery-partner:{order.pk}:{order.delivery_partner_id}")
        create_notification(order.delivery_partner,"delivery.assigned","New delivery assignment",f"Order #{order.pk} is ready at {order.restaurant.name}.","/partner",f"assignment:{order.pk}:{order.delivery_partner_id}")
