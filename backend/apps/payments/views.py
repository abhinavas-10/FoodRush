import hashlib
import hmac
import json
from decimal import Decimal
from django.conf import settings
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from rest_framework import status
from rest_framework.exceptions import APIException, ValidationError, PermissionDenied
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from apps.cart.permissions import IsCustomer
from apps.notifications.services import create_notification
from apps.orders.events import schedule_order_update
from apps.orders.models import Order
from .models import PaymentTransaction, PaymentWebhookEvent

def payment_data(payment):
    return {"id":payment.pk,"order_id":payment.order_id,"provider":payment.provider,"status":payment.status,"amount_minor":payment.amount_minor,"currency":payment.currency,"provider_order_id":payment.provider_order_id,"provider_payment_id":payment.provider_payment_id,"provider_refund_id":payment.provider_refund_id,"failure_reason":payment.failure_reason,"created_at":payment.created_at,"updated_at":payment.updated_at}

def reconcile(payment, new_status, payment_id="", reason=""):
    if payment.status == new_status or payment.status == PaymentTransaction.Status.REFUNDED:
        return False
    if payment.status == PaymentTransaction.Status.PAID and new_status != PaymentTransaction.Status.REFUNDED:
        return False
    if new_status == PaymentTransaction.Status.REFUNDED and payment.status != PaymentTransaction.Status.PAID:
        return False
    if payment.status in {PaymentTransaction.Status.FAILED,PaymentTransaction.Status.CANCELLED} and new_status != PaymentTransaction.Status.PAID:
        return False
    order=Order.objects.select_for_update().get(pk=payment.order_id)
    if new_status==PaymentTransaction.Status.PAID and PaymentTransaction.objects.filter(order=order,status=PaymentTransaction.Status.PAID).exclude(pk=payment.pk).exists():
        duplicate_reason="Duplicate payment detected; refund reconciliation was started."
        if payment.provider==PaymentTransaction.Provider.SIMULATION:
            payment.status=PaymentTransaction.Status.REFUNDED;payment.failure_reason=duplicate_reason
            payment.provider_payment_id=payment_id or payment.provider_payment_id
            payment.save(update_fields=["status","failure_reason","provider_payment_id","updated_at"])
            create_notification(order.customer,"payment.refunded","Duplicate test payment reversed",f"A duplicate test payment for order #{order.pk} was reversed.",f"/orders/{order.pk}",f"payment:{payment.pk}:refunded")
            schedule_order_update(order.pk,"payment")
            return False
        if payment.provider==PaymentTransaction.Provider.RAZORPAY and payment_id:
            try:
                import razorpay
                client=razorpay.Client(auth=(settings.RAZORPAY_KEY_ID,settings.RAZORPAY_KEY_SECRET))
                refund=client.payment.refund(payment_id,{"amount":payment.amount_minor})
                payment.provider_refund_id=refund.get("id")
                payment.failure_reason=duplicate_reason
            except Exception:
                payment.failure_reason="Duplicate test payment captured. Automatic refund failed; payment support review is required."
            payment.status=PaymentTransaction.Status.PAID
            payment.provider_payment_id=payment_id
            payment.save(update_fields=["status","provider_payment_id","provider_refund_id","failure_reason","updated_at"])
            create_notification(order.customer,"payment.paid","Payment reconciliation needed",f"A duplicate payment for order #{order.pk} needs reconciliation.",f"/orders/{order.pk}",f"payment:{payment.pk}:duplicate")
            schedule_order_update(order.pk,"payment")
            return False
    payment.status=new_status
    payment.provider_payment_id=payment_id or payment.provider_payment_id
    payment.failure_reason=reason[:240]
    payment.save(update_fields=["status","provider_payment_id","failure_reason","updated_at"])
    remaining_paid=PaymentTransaction.objects.filter(order=order,status=PaymentTransaction.Status.PAID).exclude(pk=payment.pk).exists()
    order.payment_status=Order.PaymentState.PAID if remaining_paid else new_status
    order.save(update_fields=["payment_status","updated_at"])
    create_notification(order.customer, f"payment.{new_status}", "Payment received" if new_status=="paid" else "Payment update", f"Payment for order #{order.pk}: {new_status}.", f"/orders/{order.pk}", f"payment:{payment.pk}:{new_status}")
    schedule_order_update(order.pk, "payment")
    return True

class PaymentFeatureView(APIView):
    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if not settings.ONLINE_PAYMENTS_ENABLED:
            raise PermissionDenied("Online Payment — Coming Soon. No payment will be collected.")

class OrderPaymentView(PaymentFeatureView):
    permission_classes=[IsCustomer]
    throttle_classes=[ScopedRateThrottle]
    throttle_scope="payments"
    def post(self,request,order_id):
        with transaction.atomic():
            order=get_object_or_404(Order.objects.select_for_update().filter(customer=request.user),pk=order_id)
            if order.status!=Order.Status.PLACED: raise ValidationError({"payment":"Only placed orders can start or retry payment."})
            if order.payment_method!="online": raise ValidationError({"payment":"This order uses cash on delivery."})
            if order.payment_status==Order.PaymentState.PAID: raise ValidationError({"payment":"This order is already paid."})
            amount_minor=int((order.total*100).quantize(Decimal("1")))
            latest=PaymentTransaction.objects.select_for_update().filter(order=order).order_by("-created_at").first()
            if latest and latest.status==PaymentTransaction.Status.PENDING:
                return Response({**payment_data(latest),"key_id":settings.RAZORPAY_KEY_ID if latest.provider==PaymentTransaction.Provider.RAZORPAY else "","simulation":latest.provider==PaymentTransaction.Provider.SIMULATION})
            if latest and latest.status==PaymentTransaction.Status.PAID:
                raise ValidationError({"payment":"This order is already paid."})
            configured=bool(settings.RAZORPAY_KEY_ID and settings.RAZORPAY_KEY_SECRET)
            if configured and not settings.RAZORPAY_KEY_ID.startswith("rzp_test_"):
                raise APIException("Only Razorpay Test Mode keys are accepted by this application.")
            if not configured and not settings.DEBUG:
                raise APIException("Online payments are not configured.")
            provider=PaymentTransaction.Provider.RAZORPAY if configured else PaymentTransaction.Provider.SIMULATION
            payment=PaymentTransaction.objects.create(order=order,initiated_by=request.user,provider=provider,amount_minor=amount_minor)
            order.payment_status=Order.PaymentState.PENDING; order.save(update_fields=["payment_status","updated_at"])
            if provider==PaymentTransaction.Provider.SIMULATION:
                payment.provider_order_id=f"dev_order_{payment.pk}"
                payment.save(update_fields=["provider_order_id"])
                return Response({**payment_data(payment),"key_id":"","simulation":True},status=status.HTTP_201_CREATED)
            try:
                import razorpay
                client=razorpay.Client(auth=(settings.RAZORPAY_KEY_ID,settings.RAZORPAY_KEY_SECRET))
                result=client.order.create({"amount":amount_minor,"currency":"INR","receipt":f"fr-{order.pk}-{payment.pk}","notes":{"foodrush_order_id":str(order.pk),"foodrush_attempt_id":str(payment.pk)}})
            except Exception as exc:
                reconcile(payment,PaymentTransaction.Status.FAILED,reason="Razorpay test order creation failed.")
                return Response({"detail":"Could not start the Razorpay test checkout. You can retry this payment."},status=status.HTTP_503_SERVICE_UNAVAILABLE)
            payment.provider_order_id=result["id"]; payment.save(update_fields=["provider_order_id"])
            return Response({**payment_data(payment),"key_id":settings.RAZORPAY_KEY_ID,"simulation":False},status=status.HTTP_201_CREATED)

class PaymentVerifyView(PaymentFeatureView):
    permission_classes=[IsCustomer]
    throttle_classes=[ScopedRateThrottle]
    throttle_scope="payments"
    def post(self,request):
        order_id=request.data.get("razorpay_order_id"); payment_id=request.data.get("razorpay_payment_id"); signature=request.data.get("razorpay_signature")
        if not all(isinstance(v,str) and v for v in (order_id,payment_id,signature)): raise ValidationError({"payment":"Payment callback fields are required."})
        with transaction.atomic():
            payment=get_object_or_404(PaymentTransaction.objects.select_for_update().select_related("order"),provider_order_id=order_id,order__customer=request.user,provider=PaymentTransaction.Provider.RAZORPAY)
            expected=hmac.new(settings.RAZORPAY_KEY_SECRET.encode(),f"{order_id}|{payment_id}".encode(),hashlib.sha256).hexdigest()
            if not settings.RAZORPAY_KEY_SECRET or not hmac.compare_digest(expected,signature): raise ValidationError({"signature":"Payment signature is invalid."})
            reconcile(payment,PaymentTransaction.Status.PAID,payment_id)
        return Response(payment_data(payment))

@method_decorator(csrf_exempt,name="dispatch")
class PaymentWebhookView(PaymentFeatureView):
    permission_classes=[AllowAny]
    authentication_classes=[]
    throttle_classes=[]
    def post(self,request):
        secret=settings.RAZORPAY_WEBHOOK_SECRET
        supplied=request.headers.get("X-Razorpay-Signature","")
        if not secret: return HttpResponse("Webhook is not configured",status=503)
        expected=hmac.new(secret.encode(),request.body,hashlib.sha256).hexdigest()
        if not supplied or not hmac.compare_digest(expected,supplied): return HttpResponse("Invalid webhook signature",status=400)
        try:
            body=json.loads(request.body)
            event_id=request.headers.get("X-Razorpay-Event-Id")
            entity=body["payload"]["payment"]["entity"] if body.get("event", "").startswith("payment.") else body["payload"]["refund"]["entity"]
        except (ValueError,KeyError,TypeError): return HttpResponse("Invalid webhook payload",status=400)
        event_type=body.get("event","")
        transitions={"payment.captured":PaymentTransaction.Status.PAID,"payment.failed":PaymentTransaction.Status.FAILED,"refund.processed":PaymentTransaction.Status.REFUNDED}
        target=transitions.get(event_type)
        if not event_id or not target: return HttpResponse("Unsupported webhook event",status=400)
        provider_order=entity.get("order_id")
        with transaction.atomic():
            lookup={"provider_payment_id":entity.get("payment_id")} if event_type=="refund.processed" else {"provider_order_id":provider_order}
            payment=PaymentTransaction.objects.select_for_update().filter(**lookup,provider=PaymentTransaction.Provider.RAZORPAY).first()
            if payment is None: return HttpResponse("Payment not found",status=404)
            event,created=PaymentWebhookEvent.objects.get_or_create(event_id=event_id,defaults={"event_type":event_type,"payment":payment})
            if created:
                payment_id=entity.get("id","") if target==PaymentTransaction.Status.PAID else ""
                reconcile(payment,target,payment_id,entity.get("error_description", ""))
        return HttpResponse(status=200)

class PaymentSimulationView(PaymentFeatureView):
    permission_classes=[IsCustomer]
    throttle_classes=[ScopedRateThrottle]
    throttle_scope="payments"
    def post(self,request,payment_id):
        if not settings.DEBUG: raise APIException("Development payment simulation is disabled.")
        outcome=request.data.get("outcome")
        if outcome not in {"success","failure"}: raise ValidationError({"outcome":"Choose success or failure."})
        with transaction.atomic():
            payment=get_object_or_404(PaymentTransaction.objects.select_for_update().select_related("order"),pk=payment_id,order__customer=request.user,provider=PaymentTransaction.Provider.SIMULATION)
            if payment.status!=PaymentTransaction.Status.PENDING: raise ValidationError({"payment":"This payment attempt is no longer pending."})
            reconcile(payment,PaymentTransaction.Status.PAID if outcome=="success" else PaymentTransaction.Status.FAILED,reason="Development simulation failed" if outcome=="failure" else "")
        return Response(payment_data(payment))

class PaymentFailureReportView(PaymentFeatureView):
    permission_classes=[IsCustomer]
    throttle_classes=[ScopedRateThrottle]
    throttle_scope="payments"
    def post(self,request,payment_id):
        with transaction.atomic():
            payment=get_object_or_404(PaymentTransaction.objects.select_for_update().select_related("order"),pk=payment_id,order__customer=request.user)
            if payment.status==PaymentTransaction.Status.PAID: return Response(payment_data(payment))
            if payment.status!=PaymentTransaction.Status.PENDING: return Response(payment_data(payment))
            reconcile(payment,PaymentTransaction.Status.FAILED,reason=str(request.data.get("reason","Checkout was closed or failed."))[:240])
        return Response(payment_data(payment))

class PaymentHistoryView(APIView):
    permission_classes=[IsCustomer]
    def get(self,request,payment_id=None):
        payments=PaymentTransaction.objects.filter(order__customer=request.user).select_related("order").order_by("-created_at")
        order_id=request.query_params.get("order_id")
        if order_id:
            try:order_id=int(order_id)
            except (TypeError,ValueError):raise ValidationError({"order_id":"Use a valid order id."})
            payments=payments.filter(order_id=order_id)
        if payment_id is not None: return Response(payment_data(get_object_or_404(payments,pk=payment_id)))
        return Response([payment_data(payment) for payment in payments[:100]])
