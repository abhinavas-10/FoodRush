import hashlib
import hmac
import json
from unittest.mock import patch
from django.test import override_settings
from rest_framework.test import APITestCase
from apps.accounts.models import User
from apps.orders.models import Order
from apps.restaurants.models import Restaurant
from .models import PaymentTransaction,PaymentWebhookEvent

class PostponedPaymentTests(APITestCase):
    def test_payment_mutations_are_disabled_without_provider_calls(self):
        customer = User.objects.create_user(username="demo-only", email="demo-only@test.local", password="SafePass!2026")
        self.client.force_authenticate(customer)
        with patch("apps.payments.views.reconcile") as reconcile_mock:
            for endpoint in ["orders/1/payment/", "payments/verify/", "payments/webhook/", "payments/1/simulate/", "payments/1/failed/"]:
                response = self.client.post(f"/api/v1/{endpoint}", {}, format="json")
                self.assertEqual(response.status_code, 403, response.data)
                self.assertIn("Coming Soon", str(response.data))
            reconcile_mock.assert_not_called()
        self.assertFalse(PaymentTransaction.objects.exists())

@override_settings(ONLINE_PAYMENTS_ENABLED=True)
class PaymentFlowTests(APITestCase):
    def setUp(self):
        self.customer=User.objects.create_user(username="payer",email="payer@test.local",password="SafePass!2026")
        self.other=User.objects.create_user(username="other-payer",email="other-payer@test.local",password="SafePass!2026")
        restaurant=Restaurant.objects.create(name="Payment Kitchen",slug="payment-kitchen",address="Pune",cuisine="Cafe",image_url="https://images.example/food.jpg")
        self.order=Order.objects.create(customer=self.customer,restaurant=restaurant,delivery_address="Street, Pune",subtotal=325,delivery_fee=25,total=350,payment_method=Order.PaymentMethod.ONLINE,payment_status=Order.PaymentState.PENDING)
        self.client.force_authenticate(self.customer)

    @override_settings(DEBUG=True,RAZORPAY_KEY_ID="",RAZORPAY_KEY_SECRET="")
    def test_development_payment_uses_server_amount_and_is_idempotent(self):
        response=self.client.post(f"/api/v1/orders/{self.order.pk}/payment/",{},format="json")
        self.assertEqual(response.status_code,201)
        payment=PaymentTransaction.objects.get(pk=response.data["id"])
        self.assertEqual(payment.amount_minor,35000)
        self.assertEqual(payment.provider,PaymentTransaction.Provider.SIMULATION)
        result=self.client.post(f"/api/v1/payments/{payment.pk}/simulate/",{"outcome":"success"},format="json")
        self.assertEqual(result.status_code,200)
        self.order.refresh_from_db(); payment.refresh_from_db()
        self.assertEqual(self.order.payment_status,Order.PaymentState.PAID)
        self.assertEqual(payment.status,PaymentTransaction.Status.PAID)
        self.assertEqual(self.client.post(f"/api/v1/payments/{payment.pk}/simulate/",{"outcome":"success"},format="json").status_code,400)

    @override_settings(DEBUG=True,RAZORPAY_KEY_ID="",RAZORPAY_KEY_SECRET="")
    def test_failed_attempt_can_be_retried_and_other_customer_cannot_read_it(self):
        first=self.client.post(f"/api/v1/orders/{self.order.pk}/payment/",{},format="json").data
        self.client.post(f"/api/v1/payments/{first['id']}/simulate/",{"outcome":"failure"},format="json")
        retry=self.client.post(f"/api/v1/orders/{self.order.pk}/payment/",{},format="json")
        self.assertEqual(retry.status_code,201)
        self.assertNotEqual(retry.data["id"],first["id"])
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(f"/api/v1/payments/{first['id']}/").status_code,404)

    @override_settings(RAZORPAY_WEBHOOK_SECRET="test-webhook-secret")
    def test_webhook_signature_and_duplicate_event_are_safe(self):
        payment=PaymentTransaction.objects.create(order=self.order,initiated_by=self.customer,provider=PaymentTransaction.Provider.RAZORPAY,status=PaymentTransaction.Status.PENDING,amount_minor=35000,provider_order_id="order_test")
        body=json.dumps({"event":"payment.captured","payload":{"payment":{"entity":{"id":"pay_test","order_id":"order_test"}}}}).encode()
        signature=hmac.new(b"test-webhook-secret",body,hashlib.sha256).hexdigest()
        path="/api/v1/payments/webhook/"
        kwargs={"content_type":"application/json","HTTP_X_RAZORPAY_SIGNATURE":signature,"HTTP_X_RAZORPAY_EVENT_ID":"evt_once"}
        self.assertEqual(self.client.generic("POST",path,data=body,**kwargs).status_code,200)
        self.assertEqual(self.client.generic("POST",path,data=body,**kwargs).status_code,200)
        payment.refresh_from_db();self.order.refresh_from_db()
        self.assertEqual(payment.status,PaymentTransaction.Status.PAID)
        self.assertEqual(self.order.payment_status,Order.PaymentState.PAID)
        self.assertEqual(PaymentWebhookEvent.objects.filter(event_id="evt_once").count(),1)

    @override_settings(RAZORPAY_WEBHOOK_SECRET="test-webhook-secret")
    def test_invalid_webhook_signature_is_rejected(self):
        response=self.client.generic("POST","/api/v1/payments/webhook/",data=b'{"event":"payment.captured"}',content_type="application/json",HTTP_X_RAZORPAY_SIGNATURE="bad",HTTP_X_RAZORPAY_EVENT_ID="evt_bad")
        self.assertEqual(response.status_code,400)

    @override_settings(DEBUG=True)
    def test_late_duplicate_simulated_success_is_recorded_as_reversed(self):
        first=PaymentTransaction.objects.create(order=self.order,initiated_by=self.customer,provider=PaymentTransaction.Provider.SIMULATION,status=PaymentTransaction.Status.PAID,amount_minor=35000,provider_order_id="dev_first")
        second=PaymentTransaction.objects.create(order=self.order,initiated_by=self.customer,provider=PaymentTransaction.Provider.SIMULATION,status=PaymentTransaction.Status.PENDING,amount_minor=35000,provider_order_id="dev_second")
        self.order.payment_status=Order.PaymentState.PAID;self.order.save(update_fields=["payment_status"])
        result=self.client.post(f"/api/v1/payments/{second.pk}/simulate/",{"outcome":"success"},format="json")
        self.assertEqual(result.status_code,200)
        second.refresh_from_db();self.order.refresh_from_db()
        self.assertEqual(second.status,PaymentTransaction.Status.REFUNDED)
        self.assertEqual(self.order.payment_status,Order.PaymentState.PAID)

    @override_settings(DEBUG=False,RAZORPAY_KEY_ID="rzp_test_key",RAZORPAY_KEY_SECRET="test-secret")
    @patch("razorpay.Client")
    def test_only_valid_server_verified_signature_marks_order_paid(self,mock_client):
        mock_client.return_value.order.create.return_value={"id":"order_test"}
        started=self.client.post(f"/api/v1/orders/{self.order.pk}/payment/",{},format="json")
        self.assertEqual(started.status_code,201)
        fields={"razorpay_order_id":"order_test","razorpay_payment_id":"pay_test"}
        valid=hmac.new(b"test-secret",b"order_test|pay_test",hashlib.sha256).hexdigest()
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.post(f"/api/v1/orders/{self.order.pk}/payment/",{},format="json").status_code,404)
        foreign=self.client.post("/api/v1/payments/verify/",{**fields,"razorpay_signature":valid},format="json")
        self.assertEqual(foreign.status_code,404)
        self.order.refresh_from_db()
        self.assertEqual(self.order.payment_status,Order.PaymentState.PENDING)
        self.client.force_authenticate(self.customer)
        bad=self.client.post("/api/v1/payments/verify/",{**fields,"razorpay_signature":"invalid"},format="json")
        self.assertEqual(bad.status_code,400)
        self.order.refresh_from_db();self.assertEqual(self.order.payment_status,Order.PaymentState.PENDING)
        verified=self.client.post("/api/v1/payments/verify/",{**fields,"razorpay_signature":valid},format="json")
        self.assertEqual(verified.status_code,200)
        self.order.refresh_from_db();self.assertEqual(self.order.payment_status,Order.PaymentState.PAID)
