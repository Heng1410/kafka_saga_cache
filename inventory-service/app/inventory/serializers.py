# WHY: serializers convert Product model to/from JSON.
from rest_framework import serializers


# WHY: Product belongs to inventory-service.
from inventory.models import Product


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product

        fields = [
            "id",
            "name",
            "price",
            "stock_quantity",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
        ]