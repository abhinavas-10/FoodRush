from decimal import Decimal
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from apps.accounts.models import User
from apps.menu.models import MenuItem
from apps.orders.models import Order, OrderLine, OrderStatusHistory
from apps.restaurants.models import Restaurant

DEMO_PREFIX="DEMO SEED DATA — not a real delivery address"

class Command(BaseCommand):
    help="Create clearly labelled local delivered-order examples for recommendation development."
    def handle(self,*args,**options):
        if not settings.DEBUG:raise CommandError("This demo data command is available only when DEBUG=true.")
        try:customer=User.objects.get(email="customer@foodrush.test",role=User.Role.CUSTOMER)
        except User.DoesNotExist:raise CommandError("Run seed_dev_accounts first to create customer@foodrush.test.")
        created=0
        with transaction.atomic():
            for slug in ("mango-tree-kitchen","the-dosa-room"):
                restaurant=Restaurant.objects.filter(slug=slug,is_published=True,is_suspended=False).first()
                if not restaurant:continue
                label=f"{DEMO_PREFIX} / {slug}"
                if Order.objects.filter(customer=customer,delivery_address=label).exists():continue
                items=list(MenuItem.objects.filter(category__restaurant=restaurant,category__is_active=True,is_available=True).order_by("id")[:2])
                if not items:continue
                subtotal=sum((item.effective_price for item in items),Decimal("0.00"))
                order=Order.objects.create(customer=customer,restaurant=restaurant,delivery_address=label,subtotal=subtotal,delivery_fee=restaurant.delivery_fee,total=subtotal+restaurant.delivery_fee,status=Order.Status.DELIVERED,payment_method=Order.PaymentMethod.COD,payment_status=Order.PaymentState.PAY_ON_DELIVERY)
                OrderLine.objects.bulk_create([OrderLine(order=order,menu_item=item,item_name=item.name,quantity=1,unit_price=item.effective_price) for item in items])
                previous=""
                for step in (Order.Status.PLACED,Order.Status.ACCEPTED,Order.Status.PREPARING,Order.Status.READY_FOR_PICKUP,Order.Status.PICKED_UP,Order.Status.OUT_FOR_DELIVERY,Order.Status.DELIVERED):
                    OrderStatusHistory.objects.create(order=order,previous_status=previous,status=step,note="Development-only demo seed",changed_by=customer)
                    previous=step
                created+=1
        self.stdout.write(self.style.SUCCESS(f"Created {created} clearly marked demo orders. No production or real customer data was used."))
