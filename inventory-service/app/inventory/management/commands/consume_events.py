# WHY: json turns Kafka message text into Python dictionaries.
import json


# WHY: settings gives us KAFKA_BOOTSTRAP_SERVERS.
from django.conf import settings


# WHY: transaction makes database changes safer.
# If one part fails, Django rolls back the whole block.
from django.db import transaction


# WHY: BaseCommand lets this run with:
# docker compose exec inventory-service python manage.py consume_events
from django.core.management.base import BaseCommand


# WHY: Consumer reads messages from Kafka.
from confluent_kafka import Consumer


# WHY: These models belong to inventory-service.
# This import is allowed.
from inventory.models import Product, StockReservation


# WHY: inventory-service needs to publish success or failure events.
from inventory.kafka_producer import publish_event


class Command(BaseCommand):
    help = "Consume Kafka events for inventory-service"

    def handle(self, *args, **options):
        consumer = Consumer({
            "bootstrap.servers": settings.KAFKA_BOOTSTRAP_SERVERS,

            # WHY: Kafka uses group.id to remember what this service has read.
            "group.id": "inventory-saga-group-v1",

            # WHY: latest means ignore old Step 6 test messages.
            # Start consumers first, then publish a new order.
            "auto.offset.reset": "latest",

            # WHY: We commit manually after processing works.
            "enable.auto.commit": False,
        })

        # WHY: inventory-service reacts to new orders and failed payments.
        consumer.subscribe([
            "order.created",
            "payment.failed",
        ])

        self.stdout.write(
            self.style.SUCCESS("✅ inventory-service saga consumer started")
        )

        try:
            while True:
                # WHY: Wait 1 second for a message.
                msg = consumer.poll(1.0)

                # WHY: No message yet.
                if msg is None:
                    continue

                # WHY: Kafka error check.
                if msg.error():
                    self.stdout.write(
                        self.style.ERROR(f"Kafka error: {msg.error()}")
                    )
                    continue

                # WHY: Convert Kafka bytes into Python dictionary.
                event = json.loads(
                    msg.value().decode("utf-8")
                )

                self.stdout.write(
                    self.style.SUCCESS("")
                )

                self.stdout.write(
                    self.style.SUCCESS(
                        f"📩 inventory-service received {msg.topic()}: {event}"
                    )
                )

                if msg.topic() == "order.created":
                    self.handle_order_created(event)

                elif msg.topic() == "payment.failed":
                    self.handle_payment_failed(event)

                # WHY: Commit only after successful handling.
                consumer.commit(msg)

        except KeyboardInterrupt:
            self.stdout.write(
                self.style.WARNING("Stopping inventory-service consumer")
            )

        finally:
            consumer.close()

    def handle_order_created(self, event):
        order_id = event["order_id"]

        product_id = int(event["product_id"])

        quantity = int(event["quantity"])

        total = event["total"]

        force_payment_fail = event.get("force_payment_fail", False)

        topic_to_publish = None

        event_to_publish = None

        try:
            with transaction.atomic():
                # WHY: Lock product row while checking stock.
                # This prevents two orders from taking the same stock at the same time.
                product = Product.objects.select_for_update().get(
                    id=product_id
                )

                # WHY: Idempotency guard.
                # If Kafka sends same event twice, do not subtract stock twice.
                existing_reservation = StockReservation.objects.filter(
                    order_id=order_id,
                    product=product,
                ).first()

                if existing_reservation:
                    topic_to_publish = "inventory.reserved"

                    event_to_publish = {
                        "event_type": "inventory.reserved",
                        "order_id": order_id,
                        "product_id": product.id,
                        "quantity": existing_reservation.quantity,
                        "total": total,
                        "force_payment_fail": force_payment_fail,
                    }

                elif product.stock_quantity < quantity:
                    topic_to_publish = "inventory.failed"

                    event_to_publish = {
                        "event_type": "inventory.failed",
                        "order_id": order_id,
                        "product_id": product_id,
                        "reason": "Not enough stock",
                    }

                else:
                    # WHY: Reserve stock by subtracting quantity.
                    product.stock_quantity -= quantity

                    product.save()

                    # WHY: Keep reservation record.
                    # If payment fails, we know what stock to release.
                    StockReservation.objects.create(
                        order_id=order_id,
                        product=product,
                        quantity=quantity,
                        status="RESERVED",
                    )

                    topic_to_publish = "inventory.reserved"

                    event_to_publish = {
                        "event_type": "inventory.reserved",
                        "order_id": order_id,
                        "product_id": product.id,
                        "quantity": quantity,
                        "total": total,
                        "force_payment_fail": force_payment_fail,
                    }

        except Product.DoesNotExist:
            topic_to_publish = "inventory.failed"

            event_to_publish = {
                "event_type": "inventory.failed",
                "order_id": order_id,
                "product_id": product_id,
                "reason": "Product does not exist",
            }

        # WHY: Publish after database work is finished.
        publish_event(
            topic_to_publish,
            event_to_publish,
        )

        if topic_to_publish == "inventory.reserved":
            self.stdout.write(
                self.style.SUCCESS(
                    f"✅ Stock reserved for order {order_id}"
                )
            )

        else:
            self.stdout.write(
                self.style.ERROR(
                    f"❌ Inventory failed for order {order_id}: {event_to_publish['reason']}"
                )
            )

    def handle_payment_failed(self, event):
        order_id = event["order_id"]

        with transaction.atomic():
            # WHY: Find active reservation for this order.
            reservation = StockReservation.objects.select_for_update().filter(
                order_id=order_id,
                status="RESERVED",
            ).first()

            if reservation is None:
                self.stdout.write(
                    self.style.WARNING(
                        f"⚠️ No reserved stock to release for order {order_id}"
                    )
                )
                return

            # WHY: Lock the product before changing stock.
            product = Product.objects.select_for_update().get(
                id=reservation.product_id
            )

            # WHY: Put the stock back because payment failed.
            product.stock_quantity += reservation.quantity

            product.save()

            # WHY: Keep audit history.
            reservation.status = "RELEASED"

            reservation.save()

        self.stdout.write(
            self.style.WARNING(
                f"↩️ Released stock for failed payment order {order_id}"
            )
        )