# WHY: APIView gives us GET method control.
from rest_framework.views import APIView


# WHY: Response returns JSON.
from rest_framework.response import Response


# WHY: status gives readable HTTP status codes.
from rest_framework import status


# WHY: Payment belongs to payment-service.
from payments.models import Payment


# WHY: PaymentSerializer formats payment data.
from payments.serializers import PaymentSerializer


class PaymentByOrderView(APIView):
    # WHY: GET /api/payments/<order_id>/ returns payment status for an order.
    def get(self, request, order_id):
        try:
            payment = Payment.objects.get(
                order_id=order_id
            )

        except Payment.DoesNotExist:
            return Response(
                {
                    "detail": "Payment not found for this order"
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = PaymentSerializer(payment)

        return Response(serializer.data)