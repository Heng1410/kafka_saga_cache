# WHY: serializers convert Payment model into JSON.
from rest_framework import serializers


# WHY: Payment belongs to payment-service.
from payments.models import Payment


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment

        fields = [
            "id",
            "order_id",
            "amount",
            "status",
            "created_at",
            "updated_at",
        ]

        # WHY: API users should only read payment data here.
        read_only_fields = fields