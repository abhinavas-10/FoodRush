from django.conf import settings
from django.db import models

class NotificationPreference(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notification_preference")
    enabled_types = models.JSONField(default=dict, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

class Notification(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    kind = models.CharField(max_length=48, db_index=True)
    title = models.CharField(max_length=120)
    body = models.CharField(max_length=280)
    link = models.CharField(max_length=240, blank=True)
    dedupe_key = models.CharField(max_length=120)
    is_read = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["user", "dedupe_key"], name="unique_user_notification_event")]
        indexes = [models.Index(fields=["user", "is_read", "created_at"])]
