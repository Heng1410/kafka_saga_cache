# WHY: BaseCommand lets us run this using python manage.py test_cache.
from django.core.management.base import BaseCommand

# WHY: cache is Django's interface to Valkey.
from django.core.cache import cache

# WHY: Product is inside the same service, so this import is allowed.
from inventory.models import Product


class Command(BaseCommand):
    help = "Test Valkey cache in inventory-service"

    def handle(self, *args, **options):
        # WHY: Get or create a product so the test always has data.
        product, created = Product.objects.get_or_create(
            name="Cache Test Laptop",
            defaults={
                "price": "999.99",
                "stock_quantity": 10,
            },
        )

        # WHY: This cache key stores one product's detail.
        cache_key = f"product:{product.id}:detail"

        # WHY: First, ask Valkey if it already has this product.
        cached_product = cache.get(cache_key)

        if cached_product:
            # WHY: If we see this, Django got the product from Valkey.
            self.stdout.write(
                self.style.SUCCESS(f"✅ CACHE HIT: {cached_product}")
            )
            return

        # WHY: If cache is empty, we build product data from PostgreSQL.
        product_data = {
            "id": product.id,
            "name": product.name,
            "price": str(product.price),
            "stock_quantity": product.stock_quantity,
        }

        # WHY: Store product data in Valkey for 5 minutes.
        cache.set(cache_key, product_data, timeout=60 * 5)

        self.stdout.write(
            self.style.WARNING(f"⚠️ CACHE MISS: saved to cache {product_data}")
        )