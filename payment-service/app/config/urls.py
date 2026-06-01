from django.contrib import admin
from django.urls import path
from django.http import JsonResponse


# WHY: Import payment API view.
from payments.views import PaymentByOrderView


def health(request):
    return JsonResponse({
        "service": "payment-service",
        "status": "healthy",
    })


urlpatterns = [
    path("admin/", admin.site.urls),

    path("health/", health),

    # WHY: There is no POST payment endpoint.
    # Payments are created internally by Kafka events.
    path("<uuid:order_id>/", PaymentByOrderView.as_view()),
]