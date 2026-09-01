import random
from decimal import Decimal, ROUND_HALF_UP

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from store.models import Category, Product


CATEGORY_CONFIG = {
    "Electronics": {"range": (1999, 149999), "nouns": ["Earbuds", "Smartwatch", "Bluetooth Speaker", "Laptop", "Power Bank", "Keyboard", "Mouse", "Monitor", "Router", "Tablet"]},
    "Fashion": {"range": (499, 6999), "nouns": ["T-Shirt", "Hoodie", "Jacket", "Jeans", "Kurta", "Dress", "Shirt", "Blazer", "Sweater", "Track Pants"]},
    "Footwear": {"range": (799, 8999), "nouns": ["Running Shoes", "Sneakers", "Sandals", "Boots", "Loafers", "Slip-ons", "Heels", "Flats", "Slides", "Training Shoes"]},
    "Home & Kitchen": {"range": (399, 24999), "nouns": ["Cookware Set", "Knife Set", "Water Bottle", "Mixer Grinder", "Storage Jar", "Coffee Maker", "Kettle", "Blender", "Air Fryer", "Bedsheet"]},
    "Beauty": {"range": (199, 6999), "nouns": ["Face Wash", "Serum", "Moisturizer", "Sunscreen", "Shampoo", "Conditioner", "Lipstick", "Perfume", "Hair Oil", "Body Lotion"]},
    "Sports & Fitness": {"range": (299, 29999), "nouns": ["Yoga Mat", "Dumbbell Set", "Resistance Bands", "Gym Gloves", "Skipping Rope", "Protein Shaker", "Treadmill", "Exercise Cycle", "Knee Support", "Sports Bottle"]},
    "Books": {"range": (149, 1499), "nouns": ["Fiction Novel", "Self Help Book", "Biography", "Business Book", "Cookbook", "Travel Guide", "Science Book", "Comics", "Children Book", "Exam Prep Book"]},
    "Toys": {"range": (199, 8999), "nouns": ["Building Blocks", "Puzzle Set", "Remote Car", "Doll House", "Board Game", "Action Figure", "STEM Kit", "Plush Toy", "Toy Train", "Art Kit"]},
    "Office Supplies": {"range": (99, 4999), "nouns": ["Notebook", "Desk Organizer", "Pen Set", "Stapler", "Planner", "Whiteboard", "Office Chair", "Laptop Stand", "Mouse Pad", "Document Folder"]},
    "Grocery": {"range": (49, 2499), "nouns": ["Organic Honey", "Basmati Rice", "Olive Oil", "Green Tea", "Dry Fruits", "Peanut Butter", "Granola", "Spice Box", "Instant Oats", "Coffee Powder"]},
    "Automotive": {"range": (199, 19999), "nouns": ["Car Vacuum", "Phone Holder", "Seat Cover", "Car Perfume", "Tyre Inflator", "Dash Cam", "Helmet", "Bike Gloves", "Jump Starter", "Car Charger"]},
    "Pet Supplies": {"range": (149, 9999), "nouns": ["Pet Bed", "Pet Bowl", "Leash", "Grooming Brush", "Pet Shampoo", "Scratching Post", "Chew Toy", "Litter Box", "Pet Carrier", "Training Pads"]},
}

ADJECTIVES = [
    "Essential",
    "Premium",
    "Smart",
    "Comfort",
    "Pro",
    "Daily",
    "Advanced",
    "Classic",
    "Ultra",
    "Prime",
]

BRANDS = [
    "Nova",
    "Aster",
    "Zenith",
    "Orbit",
    "Verve",
    "Mira",
    "Urban",
    "Summit",
    "Eco",
    "Pixel",
]

PICSUM_WIDTH = 600
PICSUM_HEIGHT = 450


class Command(BaseCommand):
    help = "Seed a product catalog with many categories and deterministic external images."

    def add_arguments(self, parser):
        parser.add_argument(
            "--count",
            type=int,
            default=80,
            help="Total products to create/update (default: 80).",
        )
        parser.add_argument(
            "--seed",
            type=int,
            default=42,
            help="Random seed for deterministic output (default: 42).",
        )
        parser.add_argument(
            "--replace",
            action="store_true",
            help="Delete existing products and categories before seeding.",
        )

    def _random_price(self, catalog_rng, minimum, maximum):
        value = Decimal(str(catalog_rng.uniform(minimum, maximum)))
        return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def _picsum_url(self, product):
        return f"https://picsum.photos/seed/{product.id}/{PICSUM_WIDTH}/{PICSUM_HEIGHT}"


    def handle(self, *args, **options):
        count = options["count"]
        if count <= 0:
            raise CommandError("--count must be greater than 0")

        seed = options["seed"]
        catalog_rng = random.Random(seed)
        replace = options["replace"]

        if replace:
            with transaction.atomic():
                Product.objects.all().delete()
                Category.objects.all().delete()
            self.stdout.write("Existing catalog removed (--replace).")

        category_names = list(CATEGORY_CONFIG.keys())
        total_categories = len(category_names)
        base = count // total_categories
        remainder = count % total_categories

        created = 0
        updated = 0
        image_urls_set = 0
        category_created = 0
        used_names = set()

        for idx, category_name in enumerate(category_names):
            category, was_created = Category.objects.get_or_create(name=category_name)
            if was_created:
                category_created += 1

            config = CATEGORY_CONFIG[category_name]
            target = base + (1 if idx < remainder else 0)

            for item_number in range(target):
                brand = catalog_rng.choice(BRANDS)
                adjective = catalog_rng.choice(ADJECTIVES)
                noun = catalog_rng.choice(config["nouns"])
                base_name = f"{brand} {adjective} {noun}"
                name = base_name
                suffix = 2
                while name in used_names:
                    name = f"{base_name} {suffix}"
                    suffix += 1
                used_names.add(name)

                price = self._random_price(catalog_rng, *config["range"])
                stock = catalog_rng.randint(5, 120)
                description = (
                    f"{adjective} {noun.lower()} designed for {category_name.lower()} needs. "
                    f"Built for reliable daily use and value."
                )

                product, was_created = Product.objects.update_or_create(
                    name=name,
                    defaults={
                        "category": category,
                        "description": description,
                        "price": price,
                        "stock": stock,
                    },
                )

                if was_created:
                    created += 1
                else:
                    updated += 1

                image_url = self._picsum_url(product)
                if product.image_url != image_url:
                    product.image_url = image_url
                    product.save(update_fields=["image_url"])
                image_urls_set += 1

                if item_number % 10 == 0:
                    self.stdout.write(f"{category_name}: processed {item_number + 1}/{target}")

        self.stdout.write(
            self.style.SUCCESS(
                "Catalog seed complete. "
                f"products_created={created}, products_updated={updated}, "
                f"categories_created={category_created}, image_urls_set={image_urls_set}"
            )
        )
