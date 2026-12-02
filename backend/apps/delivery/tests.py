from rest_framework.test import APITestCase
from apps.accounts.models import User
from apps.delivery.models import DeliveryAssignment, DeliveryAssignmentHistory, DeliveryPartnerProfile
from apps.menu.models import MenuCategory, MenuItem
from apps.orders.models import Order, OrderStatusHistory
from apps.restaurants.models import Restaurant

class DeliveryPermissionTests(APITestCase):
    def setUp(self):
        self.partner=User.objects.create_user(username="rider",email="rider@test.local",password="SafePass!2026",role=User.Role.PARTNER)
        self.other=User.objects.create_user(username="other",email="other@test.local",password="SafePass!2026",role=User.Role.PARTNER)
        self.profile=DeliveryPartnerProfile.objects.create(user=self.partner,is_approved=True,is_online=True)
        DeliveryPartnerProfile.objects.create(user=self.other,is_approved=True,is_online=True)
        restaurant=Restaurant.objects.create(name="Test",slug="delivery-test",address="Pickup road",cuisine="Cafe",image_url="https://images.example/test.jpg")
        category=MenuCategory.objects.create(restaurant=restaurant,name="Mains")
        item=MenuItem.objects.create(category=category,name="Bowl",price=100)
        self.order=Order.objects.create(customer=User.objects.create_user(username="buyer",email="buyer@test.local",password="SafePass!2026"),restaurant=restaurant,delivery_address="Drop street 1",subtotal=100,delivery_fee=40,total=140,status=Order.Status.READY_FOR_PICKUP)
        self.assignment=DeliveryAssignment.objects.create(order=self.order,partner=self.partner)
        self.order.delivery_partner=self.partner;self.order.save(update_fields=["delivery_partner"])
        self.client.force_authenticate(self.other)
    def test_partner_cannot_view_another_partners_assignment(self):
        self.assertEqual(self.client.post(f"/api/v1/partner/assignments/{self.assignment.id}/action/",{"action":"accept"},format="json").status_code,404)
    def test_assigned_partner_cannot_skip_pickup_workflow(self):
        self.client.force_authenticate(self.partner)
        response=self.client.post(f"/api/v1/partner/assignments/{self.assignment.id}/action/",{"action":"out_for_delivery"},format="json")
        self.assertEqual(response.status_code,400)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status,Order.Status.READY_FOR_PICKUP)
    def test_assignment_workflow_calculates_earnings_server_side(self):
        self.client.force_authenticate(self.partner)
        base=f"/api/v1/partner/assignments/{self.assignment.id}/action/"
        for action in ["accept","pickup","out_for_delivery","delivered"]:
            response=self.client.post(base,{"action":action,"earnings":"99999"},format="json")
            self.assertEqual(response.status_code,200)
        self.order.refresh_from_db(); self.assignment.refresh_from_db()
        self.assertEqual(self.order.status,Order.Status.DELIVERED)
        self.assertEqual(self.assignment.earnings,32)
        self.assertEqual(self.order.status_history.count(),3)

    def test_declining_assignment_reassigns_atomically_and_keeps_history(self):
        self.client.force_authenticate(self.partner)
        response=self.client.post(f"/api/v1/partner/assignments/{self.assignment.id}/action/",{"action":"decline"},format="json")
        self.assertEqual(response.status_code,200)
        self.assignment.refresh_from_db();self.order.refresh_from_db()
        self.assertEqual(self.assignment.partner,self.other)
        self.assertEqual(self.assignment.status,DeliveryAssignment.Status.OFFERED)
        self.assertEqual(self.order.delivery_partner,self.other)
        self.assertEqual(DeliveryAssignment.objects.filter(order=self.order).count(),1)
        self.assertEqual(DeliveryAssignmentHistory.objects.filter(assignment=self.assignment).count(),2)

    def test_location_updates_require_consent_and_an_active_delivery(self):
        self.client.force_authenticate(self.partner)
        denied=self.client.patch("/api/v1/partner/location/",{"latitude":12.9,"longitude":77.6},format="json")
        self.assertEqual(denied.status_code,400)
        self.order.status=Order.Status.OUT_FOR_DELIVERY;self.order.save(update_fields=["status"])
        accepted=self.client.patch("/api/v1/partner/location/",{"consent":True,"latitude":12.9,"longitude":77.6},format="json")
        self.assertEqual(accepted.status_code,200)
        self.assertTrue(DeliveryPartnerProfile.objects.get(user=self.partner).is_location_sharing)
