# WHY: cache lets us use Valkey.
from django.core.cache import cache


# WHY: APIView gives direct control over GET and POST.
from rest_framework.views import APIView


# WHY: Response returns JSON.
from rest_framework.response import Response


# WHY: status gives HTTP status codes.
from rest_framework import status


# WHY: Product belongs to inventory-service.
from inventory.models import Product


# WHY: ProductSerializer validates and formats product data.
from inventory.serializers import ProductSerializer


class ProductListCreateView(APIView):
    # WHY: GET /api/inventory/ lists all products.
    def get(self, request):
        cache_key = "product:list"

        cached_products = cache.get(cache_key)

        if cached_products:
            return Response({
                "source": "cache",
                "products": cached_products,
            })

        products = Product.objects.all().order_by("id")

        serializer = ProductSerializer(
            products,
            many=True,
        )

        # WHY: Product list can be cached for 5 minutes.
        cache.set(
            cache_key,
            serializer.data,
            timeout=60 * 5,
        )

        return Response({
            "source": "database",
            "products": serializer.data,
        })

    # WHY: POST /api/inventory/ creates a product.
    # In real production, this should be admin-protected.
    def post(self, request):
        serializer = ProductSerializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        product = serializer.save()

        # WHY: Product.save() already deletes product:list cache.
        output = ProductSerializer(product)

        return Response(
            output.data,
            status=status.HTTP_201_CREATED,
        )


class ProductDetailView(APIView):
    # WHY: GET /api/inventory/<id>/ returns one product.
    def get(self, request, pk):
        cache_key = f"product:{pk}:detail"

        cached_product = cache.get(cache_key)

        if cached_product:
            return Response({
                "source": "cache",
                "product": cached_product,
            })

        try:
            product = Product.objects.get(id=pk)

        except Product.DoesNotExist:
            return Response(
                {
                    "detail": "Product not found"
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = ProductSerializer(product)

        # WHY: Cache product detail for 5 minutes.
        cache.set(
            cache_key,
            serializer.data,
            timeout=60 * 5,
        )

        return Response({
            "source": "database",
            "product": serializer.data,
        })