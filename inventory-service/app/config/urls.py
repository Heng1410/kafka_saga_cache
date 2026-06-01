from django.contrib import admin
from django.urls import path
from django.http import JsonResponse


# WHY: Import inventory API views.
from inventory.views import ProductListCreateView, ProductDetailView


def health(request):
    return JsonResponse({
        "service": "inventory-service",
        "status": "healthy",
    })


urlpatterns = [
    path("admin/", admin.site.urls),

    path("health/", health),

    # WHY: Because nginx strips /api/inventory/,
    # this handles GET/POST http://localhost/api/inventory/
    path("", ProductListCreateView.as_view()),

    # WHY: This handles GET http://localhost/api/inventory/<id>/
    path("<int:pk>/", ProductDetailView.as_view()),
]