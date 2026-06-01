# WHY: Decimal lets us safely handle money-like values.
from decimal import Decimal


# WHY: cache lets us store order status in Valkey.
from django.core.cache import cache


# WHY: APIView gives us full control over GET and POST methods.
from rest_framework.views import APIView


# WHY: Response returns JSON responses.
from rest_framework.response import Response


# WHY: status gives readable HTTP status codes.
from rest_framework import status


# WHY: Order and SagaState belong to order-service.
from orders.models import Order, SagaState


# WHY: Serializers validate input and format output.
from orders.serializers import OrderSerializer, CreateOrderSerializer


# WHY: This publishes order.created to Kafka.
from orders.kafka_producer import publish_event


class OrderListCreateView(APIView):
    # WHY: GET /api/orders/ lists orders.
    def get(self, request):
        # WHY: Optional filter by customer_id.
        customer_id = request.query_params.get("customer_id")

        if customer_id:
            orders = Order.objects.filter(
                customer_id=customer_id
            ).order_by("-created_at")
        else:
            orders = Order.objects.all().order_by("-created_at")

        serializer = OrderSerializer(
            orders,
            many=True,
        )

        return Response(serializer.data)

    # WHY: POST /api/orders/ creates an order and starts the saga.
    def post(self, request):
        serializer = CreateOrderSerializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        data = serializer.validated_data

        # WHY: If total is not provided, use 99.99 for learning.
        total = data.get(
            "total",
            Decimal("99.99"),
        )

        # WHY: Create real order in order-service database.
        order = Order.objects.create(
            customer_id=data["customer_id"],
            product_id=data["product_id"],
            quantity=data["quantity"],
            total=total,
            status="PENDING",
        )

        # WHY: Save saga starting state before publishing Kafka event.
        SagaState.objects.update_or_create(
            order_id=order.id,
            step="STOCK_RESERVATION",
            defaults={
                "status": "PENDING",
            },
        )

        # WHY: Build event for inventory-service.
        # We do NOT call inventory-service directly.
        event = {
            "event_type": "order.created",
            "order_id": str(order.id),
            "customer_id": order.customer_id,
            "product_id": order.product_id,
            "quantity": order.quantity,
            "total": str(order.total),
            "force_payment_fail": data.get("force_payment_fail", False),
        }

        # WHY: Publish to Kafka so inventory-service can react.
        publish_event(
            "order.created",
            event,
        )

        # WHY: Delete possible stale order cache.
        cache.delete(
            f"order:{order.id}:status"
        )

        output = OrderSerializer(order)

        return Response(
            output.data,
            status=status.HTTP_201_CREATED,
        )


class OrderDetailView(APIView):
    # WHY: GET /api/orders/<id>/ returns one order status.
    def get(self, request, pk):
        cache_key = f"order:{pk}:status"

        # WHY: First try Valkey cache.
        cached_order = cache.get(cache_key)

        if cached_order:
            return Response({
                "source": "cache",
                "order": cached_order,
            })

        # WHY: If cache misses, read from PostgreSQL.
        try:
            order = Order.objects.get(id=pk)

        except Order.DoesNotExist:
            return Response(
                {
                    "detail": "Order not found"
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        order_data = {
            "id": str(order.id),
            "customer_id": order.customer_id,
            "product_id": order.product_id,
            "quantity": order.quantity,
            "total": str(order.total),
            "status": order.status,
            "created_at": order.created_at.isoformat(),
        }

        # WHY: Cache order status briefly because status can change during saga.
        cache.set(
            cache_key,
            order_data,
            timeout=60,
        )

        return Response({
            "source": "database",
            "order": order_data,
        })