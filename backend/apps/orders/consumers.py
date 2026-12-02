import asyncio
from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from rest_framework_simplejwt.authentication import JWTAuthentication
from .models import Order

class OrderConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        self.user = None
        self.groups_joined = set()
        self.auth_timeout = None
        await self.accept()
        await self.send_json({"type":"connection.ready","authenticated":False})
        self.auth_timeout=asyncio.get_running_loop().call_later(5,lambda:asyncio.create_task(self.close(code=4401)))

    async def disconnect(self, close_code):
        if self.auth_timeout:self.auth_timeout.cancel()
        for group in self.groups_joined:
            await self.channel_layer.group_discard(group, self.channel_name)
        self.groups_joined.clear()

    async def receive_json(self, content, **kwargs):
        kind = content.get("type")
        if self.user is None:
            if kind != "authenticate" or not isinstance(content.get("token"), str):
                await self.close(code=4401)
                return
            self.user = await self._authenticate(content["token"])
            if self.user is None:
                await self.close(code=4401)
                return
            if self.auth_timeout:self.auth_timeout.cancel()
            await self.send_json({"type":"connection.authenticated"})
            return
        if kind == "subscribe.order":
            try:
                order_id = int(content.get("order_id"))
            except (ValueError, TypeError):
                await self.send_json({"type":"error","detail":"A valid order id is required."})
                return
            if not await self._can_access_order(order_id):
                await self.send_json({"type":"error","detail":"Order not found or not available to this account."})
                await self.close(code=4403)
                return
            group = f"order_{order_id}"
            if group not in self.groups_joined:
                await self.channel_layer.group_add(group, self.channel_name)
                self.groups_joined.add(group)
            await self.send_json({"type":"subscription.confirmed","order_id":order_id})
            return
        if kind == "subscribe.notifications":
            group = f"notifications_{self.user.pk}"
            if group not in self.groups_joined:
                await self.channel_layer.group_add(group, self.channel_name)
                self.groups_joined.add(group)
            await self.send_json({"type":"subscription.confirmed","scope":"notifications"})
            return
        if kind == "unsubscribe.order":
            try: order_id=int(content.get("order_id"))
            except (ValueError,TypeError):return
            group=f"order_{order_id}"
            if group in self.groups_joined:
                await self.channel_layer.group_discard(group,self.channel_name); self.groups_joined.remove(group)
            return
        await self.send_json({"type":"error","detail":"Unsupported message."})

    async def order_event(self, event):
        await self.send_json(event["payload"])

    async def notification_event(self, event):
        await self.send_json({"type":"notification.new","notification":event["payload"]})

    @database_sync_to_async
    def _authenticate(self, raw_token):
        try:
            auth = JWTAuthentication()
            token = auth.get_validated_token(raw_token)
            return auth.get_user(token)
        except Exception:
            return None

    @database_sync_to_async
    def _can_access_order(self, order_id):
        order = Order.objects.select_related("restaurant").filter(pk=order_id).first()
        if order is None:
            return False
        return bool(order.customer_id == self.user.pk or order.restaurant.owner_id == self.user.pk or order.delivery_partner_id == self.user.pk or self.user.is_superuser or self.user.role == "admin")
