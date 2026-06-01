# WHY: uuid gives payments and refunds safe unique IDs.
import uuid

# WHY: models lets Django create database tables.
from django.db import models


class Payment(models.Model):
    # WHY: UUID avoids payment ID conflicts across services.
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    # WHY: We store the order ID from order-service.
    # This is NOT a ForeignKey because payment-service has its own database.
    order_id = models.UUIDField(
        unique=True
    )

    # WHY: Amount is the money charged for this order.
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    # WHY: PENDING = payment started.
    # PROCESSED = payment succeeded.
    # FAILED = payment failed.
    # REFUNDED = money was returned.
    status = models.CharField(
        max_length=20,
        choices=[
            ("PENDING", "Pending"),
            ("PROCESSED", "Processed"),
            ("FAILED", "Failed"),
            ("REFUNDED", "Refunded"),
        ],
        default="PENDING"
    )

    # WHY: created_at records when payment was created.
    created_at = models.DateTimeField(
        auto_now_add=True
    )

    # WHY: updated_at records when payment status changed.
    updated_at = models.DateTimeField(
        auto_now=True
    )

    def __str__(self):
        return f"Payment for order {self.order_id} - {self.status}"


class Refund(models.Model):
    # WHY: UUID gives every refund a safe unique ID.
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    # WHY: This can be a ForeignKey because Refund and Payment are inside the SAME service.
    # We never delete payments because payment history is important.
    payment = models.ForeignKey(
        Payment,
        on_delete=models.PROTECT,
        related_name="refunds"
    )

    # WHY: Reason explains why money was returned.
    reason = models.TextField()

    # WHY: created_at records when refund happened.
    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"Refund for payment {self.payment_id}"