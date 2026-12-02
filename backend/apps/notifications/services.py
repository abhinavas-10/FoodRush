from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db import transaction
import logging
from .models import Notification, NotificationPreference

logger=logging.getLogger(__name__)
def create_notification(user, kind, title, body, link, dedupe_key):
    if user is None or not user.is_active:
        return None
    preferences, _ = NotificationPreference.objects.get_or_create(user=user)
    enabled = preferences.enabled_types
    if enabled.get(kind, True) is False:
        return None
    notification, created = Notification.objects.get_or_create(user=user, dedupe_key=dedupe_key, defaults={"kind":kind,"title":title[:120],"body":body[:280],"link":link[:240]})
    if created:
        notification_id,user_id=notification.pk,user.pk
        transaction.on_commit(lambda: _broadcast(notification_id,user_id),robust=True)
    return notification

def _broadcast(notification_id, user_id):
    notification=Notification.objects.filter(pk=notification_id,user_id=user_id).first()
    layer=get_channel_layer()
    if notification and layer:
        try:async_to_sync(layer.group_send)(f"notifications_{user_id}", {"type":"notification_event","payload":{"id":notification.pk,"kind":notification.kind,"title":notification.title,"body":notification.body,"link":notification.link,"is_read":notification.is_read,"created_at":notification.created_at.isoformat()}})
        except Exception:logger.exception("Could not broadcast FoodRush notification for user %s",user_id)
