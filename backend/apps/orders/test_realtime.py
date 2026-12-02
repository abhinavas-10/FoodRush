from channels.db import database_sync_to_async
from channels.testing import WebsocketCommunicator
from django.contrib.auth import get_user_model
from django.test import TransactionTestCase
from rest_framework_simplejwt.tokens import RefreshToken
from apps.restaurants.models import Restaurant
from config.asgi import application
from .events import publish_order_update
from .models import Order

User=get_user_model()

class OrderWebSocketSecurityTests(TransactionTestCase):
    def setUp(self):
        self.customer=User.objects.create_user(username="ws-customer",email="ws-customer@test.local",password="SafePass!2026")
        self.other=User.objects.create_user(username="ws-other",email="ws-other@test.local",password="SafePass!2026")
        restaurant=Restaurant.objects.create(name="Socket Kitchen",slug="socket-kitchen",address="Pune",cuisine="Cafe",image_url="https://images.example/food.jpg")
        self.order=Order.objects.create(customer=self.customer,restaurant=restaurant,delivery_address="Street, Pune",subtotal=100,delivery_fee=20,total=120)
        self.customer_token = str(RefreshToken.for_user(self.customer).access_token)
        self.other_token = str(RefreshToken.for_user(self.other).access_token)

    async def connect_as(self, token):
        communicator=WebsocketCommunicator(application,"/ws/orders/",headers=[(b"origin",b"http://localhost:5173")])
        connected,_=await communicator.connect()
        self.assertTrue(connected)
        await communicator.receive_json_from()
        await communicator.send_json_to({"type":"authenticate","token":token})
        self.assertEqual((await communicator.receive_json_from())["type"],"connection.authenticated")
        return communicator

    async def test_authenticated_customer_receives_order_update(self):
        communicator=await self.connect_as(self.customer_token)
        await communicator.send_json_to({"type":"subscribe.order","order_id":self.order.pk})
        self.assertEqual((await communicator.receive_json_from())["type"],"subscription.confirmed")
        await database_sync_to_async(publish_order_update)(self.order.pk)
        message=await communicator.receive_json_from(timeout=2)
        self.assertEqual(message["type"],"order.update")
        self.assertEqual(message["order_id"],self.order.pk)
        await communicator.disconnect()

    async def test_customer_cannot_subscribe_to_another_users_order(self):
        communicator=await self.connect_as(self.other_token)
        await communicator.send_json_to({"type":"subscribe.order","order_id":self.order.pk})
        self.assertEqual((await communicator.receive_json_from())["type"],"error")
        closing = await communicator.receive_output()
        self.assertEqual(closing["type"], "websocket.close")
        self.assertEqual(closing["code"], 4403)
        await communicator.disconnect()

    async def test_connection_requires_jwt_authentication(self):
        communicator=WebsocketCommunicator(application,"/ws/orders/",headers=[(b"origin",b"http://localhost:5173")])
        connected,_=await communicator.connect()
        self.assertTrue(connected)
        await communicator.receive_json_from()
        await communicator.send_json_to({"type":"subscribe.order","order_id":self.order.pk})
        closing = await communicator.receive_output()
        self.assertEqual(closing["type"], "websocket.close")
        self.assertEqual(closing["code"], 4401)
        await communicator.disconnect()
