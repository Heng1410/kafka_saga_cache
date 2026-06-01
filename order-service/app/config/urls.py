from django.contrib import admin
from django.urls import path
from django.http import JsonResponse


# WHY: Import API views from the orders app.
from orders.views import OrderListCreateView, OrderDetailView


def health(request):
    return JsonResponse({
        "service": "order-service",
        "status": "healthy",
    })


urlpatterns = [
    path("admin/", admin.site.urls),

    # WHY: Health check endpoint.
    path("health/", health),

    # WHY: Because nginx strips /api/orders/,
    # this handles GET/POST http://localhost/api/orders/
    path("", OrderListCreateView.as_view()),

    # WHY: This handles GET http://localhost/api/orders/<uuid>/
    path("<uuid:pk>/", OrderDetailView.as_view()),
]