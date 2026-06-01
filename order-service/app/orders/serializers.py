# WHY: serializers convert Django models into JSON and JSON into Python data.
from rest_framework import serializers


# WHY: Order belongs to order-service, so this import is allowed.
from orders.models import Order


class OrderSerializer(serializers.ModelSerializer):
    # WHY: This serializer is used when returning order data to the client.
    class Meta:
        model = Order

        fields = [
            "id",
            "customer_id",
            "product_id",
            "quantity",
            "total",
            "status",
            "created_at",
        ]

        # WHY: Client should not manually control id/status/created_at.
        read_only_fields = [
            "id",
            "status",
            "created_at",
        ]


class CreateOrderSerializer(serializers.Serializer):
    # WHY: customer_id is just an ID string.
    # We do NOT use a ForeignKey because there is no shared user database.
    customer_id = serializers.CharField(max_length=100)

    # WHY: order-service stores only the product ID.
    # inventory-service owns the real Product table.
    product_id = serializers.IntegerField()

    # WHY: quantity tells inventory how many items to reserve.
    quantity = serializers.IntegerField(min_value=1)

    # WHY: For learning, we allow total in the request.
    # In a real system, price should come from pricing/catalog service.
    total = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        required=False,
    )

    # WHY: This lets us test payment failure from the API.
    force_payment_fail = serializers.BooleanField(
        required=False,
        default=False,
    )