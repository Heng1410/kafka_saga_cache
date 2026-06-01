# WHY: json turns Kafka message text into Python dictionaries.
import json


# WHY: settings gives us Kafka server address.
from django.conf import settings


# WHY: transaction makes payment creation safe.
from django.db import transaction


# WHY: BaseCommand lets this run as a Django command.
from django.core.management.base import BaseCommand


# WHY: Consumer reads Kafka messages.
from confluent_kafka import Consumer


# WHY: Payment belongs to payment-service.
from payments.models import Payment


# WHY: payment-service publishes payment.processed or payment.failed.
from payments.kafka_producer import publish_event


class Command(BaseCommand):
    help = "Consume Kafka events for payment-service"

    def handle(self, *args, **options):
        consumer = Consumer({
            "bootstrap.servers": settings.KAFKA_BOOTSTRAP_SERVERS,

            # WHY: This group is only for payment saga processing.
            "group.id": "payment-saga-group-v1",

            # WHY: Ignore old messages. Start consumer first, then publish new order.
            "auto.offset.reset": "latest",

            # WHY: Commit manually after success.
            "enable.auto.commit": False,
        })

        # WHY: Payment starts only after stock was reserved.
        consumer.subscribe([
            "inventory.reserved",
        ])

        self.stdout.write(
            self.style.SUCCESS("✅ payment-service saga consumer started")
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
                        f"📩 payment-service received {msg.topic()}: {event}"
                    )
                )

                if msg.topic() == "inventory.reserved":
                    self.handle_inventory_reserved(event)

                consumer.commit(msg)

        except KeyboardInterrupt:
            self.stdout.write(
                self.style.WARNING("Stopping payment-service consumer")
            )

        finally:
            consumer.close()

    def handle_inventory_reserved(self, event):
        order_id = event["order_id"]

        total = event["total"]

        force_payment_fail = event.get("force_payment_fail", False)

        if force_payment_fail:
            # WHY: Save failed payment record for audit history.
            Payment.objects.get_or_create(
                order_id=order_id,
                defaults={
                    "amount": total,
                    "status": "FAILED",
                },
            )

            failed_event = {
                "event_type": "payment.failed",
                "order_id": order_id,
                "reason": "Forced payment failure for test",
            }

            publish_event(
                "payment.failed",
                failed_event,
            )

            self.stdout.write(
                self.style.ERROR(
                    f"❌ Payment failed for order {order_id}"
                )
            )

            return

        with transaction.atomic():
            # WHY: Idempotency guard.
            # If Kafka sends same event twice, do not create payment twice.
            payment, created = Payment.objects.get_or_create(
                order_id=order_id,
                defaults={
                    "amount": total,
                    "status": "PROCESSED",
                },
            )

            if not created:
                self.stdout.write(
                    self.style.WARNING(
                        f"⚠️ Payment already exists for order {order_id}"
                    )
                )

        processed_event = {
            "event_type": "payment.processed",
            "order_id": order_id,
            "payment_id": str(payment.id),
            "amount": str(payment.amount),
        }

        publish_event(
            "payment.processed",
            processed_event,
        )

        self.stdout.write(
            self.style.SUCCESS(
                f"✅ Payment processed for order {order_id}"
            )
        )