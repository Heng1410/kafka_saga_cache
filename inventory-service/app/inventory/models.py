# WHY: uuid gives stock reservations globally unique IDs.
import uuid

# WHY: models lets Django create database tables.
from django.db import models

# WHY: cache lets us delete old Valkey cached data when product changes.
from django.core.cache import cache


class Product(models.Model):
    # WHY: Product can use normal integer IDs because inventory-service owns this table.
    # Other services may store this ID, but they do not control this table.
    name = models.CharField(
        max_length=255
    )

    # WHY: price belongs to inventory because inventory owns product information.
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    # WHY: stock_quantity tells us how many items are available.
    stock_quantity = models.PositiveIntegerField(
        default=0
    )

    # WHY: created_at helps us know when a product was added.
    created_at = models.DateTimeField(
        auto_now_add=True
    )

    # WHY: updated_at helps cache invalidation later.
    updated_at = models.DateTimeField(
        auto_now=True
    )

    def save(self, *args, **kwargs):
        # WHY: First save the real product data into PostgreSQL.
        super().save(*args, **kwargs)

        # WHY: Delete this product's cached detail.
        # If price or stock changed, old cache must disappear.
        cache.delete(f"product:{self.id}:detail")

        # WHY: Delete the cached product list too.
        # The product list may contain old price, name, or stock.
        cache.delete("product:list")

    def __str__(self):
        return f"{self.name} - stock: {self.stock_quantity}"


class StockReservation(models.Model):
    # WHY: UUID avoids reservation ID conflicts.
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    # WHY: This stores the order ID from order-service.
    # It is NOT a ForeignKey because order-service has its own database.
    order_id = models.UUIDField()

    # WHY: This is safe as a ForeignKey because Product is inside the SAME service.
    # inventory-service owns both Product and StockReservation.
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="reservations"
    )

    # WHY: Quantity tells us how much stock was reserved for the order.
    quantity = models.PositiveIntegerField()

    # WHY: RESERVED = stock is temporarily locked.
    # RELEASED = payment failed, so stock was returned.
    # CONFIRMED = payment succeeded, so stock is permanently used.
    status = models.CharField(
        max_length=20,
        choices=[
            ("RESERVED", "Reserved"),
            ("RELEASED", "Released"),
            ("CONFIRMED", "Confirmed"),
        ],
        default="RESERVED"
    )

    # WHY: created_at helps us audit when stock was reserved.
    created_at = models.DateTimeField(
        auto_now_add=True
    )

    # WHY: updated_at helps us know when reservation status changed.
    updated_at = models.DateTimeField(
        auto_now=True
    )

    # WHY: One order should not reserve the same product twice accidentally.
    class Meta:
        unique_together = ("order_id", "product")

    def __str__(self):
        return f"Reservation {self.id} - {self.status}"