# WHY: json turns Kafka message text into Python dictionaries.
import json


# WHY: settings gives us Kafka server address.
from django.conf import settings


# WHY: transaction makes order/saga updates safe.
from django.db import transaction


# WHY: BaseCommand lets this run with manage.py.
from django.core.management.base import BaseCommand


# WHY: Consumer reads Kafka messages.
from confluent_kafka import Consumer


# WHY: These models belong to order-service.
from orders.models import Order, SagaState


class Command(BaseCommand):
    help = "Consume Kafka events for order-service"

    def handle(self, *args, **options):
        consumer = Consumer({
            "bootstrap.servers": settings.KAFKA_BOOTSTRAP_SERVERS,

            # WHY: This group is only for order saga processing.
            "group.id": "order-saga-group-v1",

            # WHY: Ignore old messages. Start consumer first, then publish new order.
            "auto.offset.reset": "latest",

            # WHY: Commit after processing.
            "enable.auto.commit": False,
        })

        # WHY: order-service listens for saga result events.
        consumer.subscribe([
            "inventory.failed",
            "payment.processed",
            "payment.failed",
        ])

        self.stdout.write(
            self.style.SUCCESS("✅ order-service saga consumer started")
        )

        try:
            while True:
                msg = consumer.poll(1.0)

                if msg is None:
                    continue

                if msg.error():
                    self.stdout.write(
                        self.style.ERROR(f"Kafka error: {msg.error()}")
                    )
                    continue

                event = json.loads(
                    msg.value().decode("utf-8")
                )

                self.stdout.write(
                    self.style.SUCCESS("")
                )

                self.stdout.write(
                    self.style.SUCCESS(
                        f"📩 order-service received {msg.topic()}: {event}"
                    )
                )

                if msg.topic() == "inventory.failed":
                    self.cancel_order(
                        event=event,
                        failed_step="STOCK_RESERVATION",
                    )

                elif msg.topic() == "payment.failed":
                    self.cancel_order(
                        event=event,
                        failed_step="PAYMENT",
                    )

                elif msg.topic() == "payment.processed":
                    self.confirm_order(event)

                consumer.commit(msg)

        except KeyboardInterrupt:
            self.stdout.write(
                self.style.WARNING("Stopping order-service consumer")
            )

        finally:
            consumer.close()

    def cancel_order(self, event, failed_step):
        order_id = event["order_id"]

        reason = event.get("reason", "Saga failed")

        with transaction.atomic():
            order = Order.objects.select_for_update().filter(
                id=order_id
            ).first()

            if order is None:
                self.stdout.write(
                    self.style.ERROR(
                        f"❌ Order {order_id} not found"
                    )
                )
                return

            # WHY: Idempotency guard.
            # If already cancelled, do not cancel again.
            if order.status == "CANCELLED":
                self.stdout.write(
                    self.style.WARNING(
                        f"⚠️ Order {order_id} already cancelled"
                    )
                )
                return

            order.status = "CANCELLED"

            order.save()

            SagaState.objects.update_or_create(
                order_id=order.id,
                step=failed_step,
                defaults={
                    "status": "FAILED",
                },
            )

            SagaState.objects.update_or_create(
                order_id=order.id,
                step="FAILED",
                defaults={
                    "status": "FAILED",
                },
            )

        self.stdout.write(
            self.style.ERROR(
                f"❌ Order {order_id} CANCELLED. Reason: {reason}"
            )
        )

    def confirm_order(self, event):
        order_id = event["order_id"]

        with transaction.atomic():
            order = Order.objects.select_for_update().filter(
                id=order_id
            ).first()

            if order is None:
                self.stdout.write(
                    self.style.ERROR(
                        f"❌ Order {order_id} not found"
                    )
                )
                return

            # WHY: Idempotency guard.
            # If already confirmed, do not confirm again.
            if order.status == "CONFIRMED":
                self.stdout.write(
                    self.style.WARNING(
                        f"⚠️ Order {order_id} already confirmed"
                    )
                )
                return

            order.status = "CONFIRMED"

            order.save()

            SagaState.objects.update_or_create(
                order_id=order.id,
                step="PAYMENT",
                defaults={
                    "status": "SUCCESS",
                },
            )

            SagaState.objects.update_or_create(
                order_id=order.id,
                step="DONE",
                defaults={
                    "status": "SUCCESS",
                },
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"✅ Order {order_id} CONFIRMED"
            )
        )