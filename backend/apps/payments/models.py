import uuid
from django.conf import settings
from django.db import models

class PaymentTransaction(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        PAID = "paid", "Paid"
        FAILED = "failed", "Failed"
        REFUNDED = "refunded", "Refunded"
        CANCELLED = "cancelled", "Cancelled"
    class Provider(models.TextChoices):
        RAZORPAY = "razorpay", "Razorpay test mode"
        SIMULATION = "simulation", "Development simulation"
        COD = "cod", "Cash on delivery"
    idempotency_key = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    order = models.ForeignKey("orders.Order", on_delete=models.PROTECT, related_name="payment_transactions")
    initiated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="payment_attempts")
    provider = models.CharField(max_length=16, choices=Provider.choices)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING, db_index=True)
    amount_minor = models.PositiveBigIntegerField()
    currency = models.CharField(max_length=3, default="INR")
    provider_order_id = models.CharField(max_length=100, blank=True, db_index=True)
    provider_payment_id = models.CharField(max_length=100, blank=True, null=True, unique=True)
    provider_refund_id = models.CharField(max_length=100, blank=True, null=True, unique=True)
    failure_reason = models.CharField(max_length=240, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["order", "status", "created_at"])]

class PaymentWebhookEvent(models.Model):
    event_id = models.CharField(max_length=160, unique=True)
    event_type = models.CharField(max_length=100)
    payment = models.ForeignKey(PaymentTransaction, on_delete=models.PROTECT, related_name="webhook_events")
    received_at = models.DateTimeField(auto_now_add=True)
