# WHY: BaseCommand lets Django run this file as:
# python manage.py test_order_cache
from django.core.management.base import BaseCommand

# WHY: cache is Django's interface to Valkey.
from django.core.cache import cache

# WHY: Order belongs to order-service, so this import is allowed.
from orders.models import Order


class Command(BaseCommand):
    help = "Test Valkey cache in order-service"

    def handle(self, *args, **options):
        # WHY: Find an existing test order if one already exists.
        order = Order.objects.filter(
            customer_id="cache-test-customer",
            product_id=1,
            quantity=1,
        ).first()

        # WHY: If no test order exists, create one in PostgreSQL.
        if order is None:
            order = Order.objects.create(
                customer_id="cache-test-customer",
                product_id=1,
                quantity=1,
                total="99.99",
                status="PENDING",
            )

        # WHY: This is the Valkey key for this order's status.
        cache_key = f"order:{order.id}:status"

        # WHY: First ask Valkey if it already has the order status.
        cached_status = cache.get(cache_key)

        if cached_status:
            # WHY: If this prints, data came from Valkey.
            self.stdout.write(
                self.style.SUCCESS(f"✅ CACHE HIT: {cached_status}")
            )
            return

        # WHY: If Valkey is empty, build data from PostgreSQL.
        order_data = {
            "order_id": str(order.id),
            "status": order.status,
            "total": str(order.total),
        }

        # WHY: Cache order status for 60 seconds.
        # Order status changes quickly during saga, so short cache is safer.
        cache.set(cache_key, order_data, timeout=60)

        self.stdout.write(
            self.style.WARNING(f"⚠️ CACHE MISS: saved to cache {order_data}")
        )