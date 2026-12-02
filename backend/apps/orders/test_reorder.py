from rest_framework.test import APITestCase
from apps.accounts.models import User
from apps.cart.models import Cart
from apps.menu.models import MenuCategory,MenuItem,MenuOption,MenuOptionGroup
from apps.orders.models import Order,OrderLine
from apps.restaurants.models import Restaurant

class OrderReorderPermissionTests(APITestCase):
    def setUp(self):
        self.customer=User.objects.create_user(username="repeat-buyer",email="repeat@test.local",password="SafePass!2026")
        self.other=User.objects.create_user(username="repeat-other",email="repeat-other@test.local",password="SafePass!2026")
        self.restaurant=Restaurant.objects.create(name="Repeat Kitchen",slug="repeat-kitchen",address="Pune",cuisine="Cafe",image_url="https://images.example/food.jpg")
        category=MenuCategory.objects.create(restaurant=self.restaurant,name="Mains")
        self.item=MenuItem.objects.create(category=category,name="Noodle bowl",price=180)
        group=MenuOptionGroup.objects.create(item=self.item,name="Sides")
        option=MenuOption.objects.create(group=group,name="Extra tofu",price_delta=35)
        self.order=Order.objects.create(customer=self.customer,restaurant=self.restaurant,delivery_address="Street, Pune",subtotal=215,delivery_fee=20,total=235)
        OrderLine.objects.create(order=self.order,menu_item=self.item,item_name=self.item.name,quantity=1,unit_price=215,options_snapshot=[{"id":option.pk,"name":option.name,"price_delta":"35.00"}])
    def test_customer_can_reorder_snapshot_options_to_own_cart(self):
        self.client.force_authenticate(self.customer)
        response=self.client.post(f"/api/v1/orders/{self.order.pk}/reorder/")
        self.assertEqual(response.status_code,201)
        cart=Cart.objects.get(user=self.customer)
        self.assertEqual(cart.restaurant,self.restaurant)
        self.assertEqual(cart.lines.get().selected_option_ids,[self.order.lines.get().options_snapshot[0]["id"]])
    def test_other_customer_cannot_reorder_private_order(self):
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.post(f"/api/v1/orders/{self.order.pk}/reorder/").status_code,404)
