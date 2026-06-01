# WHY: BaseCommand lets Django run this file as:
# docker compose exec order-service python manage.py publish_test_event
from django.core.management.base import BaseCommand


# WHY: Order and SagaState belong to order-service.
# This import is allowed because we are inside order-service.
from orders.models import Order, SagaState


# WHY: This helper sends messages into Kafka.
from orders.kafka_producer import publish_event


class Command(BaseCommand):
    help = "Create a test order and publish order.created Kafka event"

    def add_arguments(self, parser):
        # WHY: Lets us test different product IDs without editing code.
        parser.add_argument(
            "--product-id",
            type=int,
            default=1,
        )

        # WHY: Lets us test success or inventory failure.
        # Example: quantity 999 should fail if stock is too low.
        parser.add_argument(
            "--quantity",
            type=int,
            default=1,
        )

        # WHY: Lets us test payment failure later.
        parser.add_argument(
            "--force-payment-fail",
            action="store_true",
        )

    def handle(self, *args, **options):
        product_id = options["product_id"]

        quantity = options["quantity"]

        force_payment_fail = options["force_payment_fail"]

        total = "99.99"

        # WHY: Create a real order in order-service database.
        # This starts as PENDING because inventory and payment are not done yet.
        order = Order.objects.create(
            customer_id="test-customer-123",
            product_id=product_id,
            quantity=quantity,
            total=total,
            status="PENDING",
        )

        # WHY: Save saga state before publishing the event.
        # This is our recovery note if the system crashes later.
        SagaState.objects.update_or_create(
            order_id=order.id,
            step="STOCK_RESERVATION",
            defaults={
                "status": "PENDING",
            },
        )

        # WHY: This event contains only data inventory-service needs.
        # We do NOT import inventory-service models.
        event = {
            "event_type": "order.created",
            "order_id": str(order.id),
            "customer_id": order.customer_id,
            "product_id": order.product_id,
            "quantity": order.quantity,
            "total": str(order.total),
            "force_payment_fail": force_payment_fail,
        }

        # WHY: Send the event to Kafka.
        # inventory-service listens to order.created.
        publish_event("order.created", event)

        self.stdout.write(
            self.style.SUCCESS("")
        )

        self.stdout.write(
            self.style.SUCCESS(f"✅ Created order: {order.id}")
        )

        self.stdout.write(
            self.style.SUCCESS("✅ Published topic: order.created")
        )

        self.stdout.write(
            self.style.SUCCESS(f"📦 Event: {event}")
        )