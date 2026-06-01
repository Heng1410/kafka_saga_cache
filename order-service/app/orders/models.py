# WHY: uuid lets us create globally unique IDs.
# In microservices, UUID is safer than simple 1, 2, 3 integer IDs
# because many services may create records independently.
import uuid

# WHY: models is Django's tool for creating database tables from Python classes.
from django.db import models


class Order(models.Model):
    # WHY: A UUID avoids ID conflicts between services.
    # Example: order-service can create IDs without asking another service.
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    # WHY: We store only the customer ID, not a foreign key.
    # There is no shared user database in this microservice system.
    customer_id = models.CharField(
        max_length=100
    )

    # WHY: We store only the product ID from inventory-service.
    # We do NOT import Product from inventory-service.
    product_id = models.IntegerField()

    # WHY: Quantity tells inventory-service how many items to reserve.
    quantity = models.PositiveIntegerField()

    # WHY: total stores the final money amount for the order.
    # max_digits=10 means up to 10 digits total.
    # decimal_places=2 means 2 digits after the decimal point.
    total = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )

    # WHY: status tells us where the order is in the saga process.
    # PENDING = order created but not finished.
    # CONFIRMED = stock reserved and payment processed.
    # CANCELLED = something failed, so the order was cancelled.
    status = models.CharField(
        max_length=20,
        choices=[
            ("PENDING", "Pending"),
            ("CONFIRMED", "Confirmed"),
            ("CANCELLED", "Cancelled"),
        ],
        default="PENDING"
    )

    # WHY: Automatically records when the order was created.
    created_at = models.DateTimeField(
        auto_now_add=True
    )

    # WHY: This makes the object readable in Django admin and logs.
    def __str__(self):
        return f"Order {self.id} - {self.status}"


class SagaState(models.Model):
    # WHY: This tracks which order the saga belongs to.
    # It is not a ForeignKey because saga events may come from Kafka.
    order_id = models.UUIDField()

    # WHY: step tells us which part of the saga we are tracking.
    # STOCK_RESERVATION = inventory step.
    # PAYMENT = payment step.
    # DONE = saga finished.
    # FAILED = saga failed.
    step = models.CharField(
        max_length=50,
        choices=[
            ("STOCK_RESERVATION", "Stock Reservation"),
            ("PAYMENT", "Payment"),
            ("DONE", "Done"),
            ("FAILED", "Failed"),
        ]
    )

    # WHY: status tells us whether this saga step worked or failed.
    status = models.CharField(
        max_length=20,
        choices=[
            ("PENDING", "Pending"),
            ("SUCCESS", "Success"),
            ("COMPENSATING", "Compensating"),
            ("FAILED", "Failed"),
        ],
        default="PENDING"
    )

    # WHY: updated_at changes every time we save this row.
    # If the server crashes, we can check the last known saga state.
    updated_at = models.DateTimeField(
        auto_now=True
    )

    # WHY: Prevents duplicate saga records for the same order and step.
    class Meta:
        unique_together = ("order_id", "step")

    def __str__(self):
        return f"Saga {self.order_id} - {self.step} - {self.status}"