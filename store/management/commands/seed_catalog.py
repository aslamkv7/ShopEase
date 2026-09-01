import random
import re
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.text import slugify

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

STATIC_SEED_IMAGE_PREFIX = "store/seed_products"

CATEGORY_IMAGE_KEYWORDS = {
    "Electronics": [
        "airpods",
        "echo",
        "watch",
        "keyboard",
        "mouse",
        "monitor",
        "power",
        "lenovo",
        "sony",
    ],
    "Fashion": [
        "shirt",
        "t-shirt",
        "tshirt",
        "jacket",
        "dress",
        "handbag",
        "wallet",
        "sunglasses",
    ],
    "Footwear": ["sneakers", "shoes", "running"],
    "Home & Kitchen": [
        "coffee",
        "cookbook",
        "lamp",
        "clock",
        "bookshelf",
        "ceramic",
        "mug",
    ],
    "Beauty": ["beauty", "care", "perfume", "lipstick", "wash", "serum"],
    "Sports & Fitness": ["dumbbells", "fitness", "football", "yoga", "sports"],
    "Books": ["book", "novel", "guide", "children", "story", "fantasy", "self-improvement"],
    "Toys": ["toys", "blocks", "puzzle", "game", "kit"],
    "Office Supplies": ["office", "supplies", "notebook", "desk", "planner"],
    "Grocery": ["grocery", "food", "honey", "rice", "tea", "coffee"],
    "Automotive": ["automotive", "car", "bike", "helmet", "tyre"],
    "Pet Supplies": ["pet", "supplies", "bowl", "leash", "toy"],
}


class Command(BaseCommand):
    help = "Seed a large product catalog with many categories and optional high-quality images."

    def add_arguments(self, parser):
        parser.add_argument(
            "--count",
            type=int,
            default=120,
            help="Total products to create/update (default: 120).",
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
        parser.add_argument(
            "--download-images",
            action="store_true",
            help="Download high-resolution placeholder images from picsum.photos.",
        )
        parser.add_argument(
            "--image-width",
            type=int,
            default=1200,
            help="Downloaded image width (default: 1200).",
        )
        parser.add_argument(
            "--image-height",
            type=int,
            default=1200,
            help="Downloaded image height (default: 1200).",
        )
        parser.add_argument(
            "--timeout",
            type=int,
            default=20,
            help="Image download timeout in seconds (default: 20).",
        )

    def _random_price(self, catalog_rng, minimum, maximum):
        value = Decimal(str(catalog_rng.uniform(minimum, maximum)))
        return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def _download_image(self, product_name, width, height, timeout):
        slug = slugify(product_name) or "product"
        url = f"https://picsum.photos/seed/{slug}/{width}/{height}"
        request = Request(url, headers={"User-Agent": "simple-ecom-seeder/1.0"})
        with urlopen(request, timeout=timeout) as response:
            content = response.read()
        filename = f"{slug[:80]}-{width}x{height}.jpg"
        return filename, ContentFile(content)

    def _existing_local_images(self):
        image_dir = Path(settings.MEDIA_ROOT) / "products"
        if not image_dir.exists():
            return []
        allowed = {".jpg", ".jpeg", ".png", ".webp", ".jfif"}
        return [p for p in image_dir.iterdir() if p.is_file() and p.suffix.lower() in allowed]

    def _static_seed_images(self):
        image_dir = Path(__file__).resolve().parents[2] / "static" / "store" / "seed_products"
        if not image_dir.exists():
            return []
        allowed = {".jpg", ".jpeg", ".png", ".webp", ".jfif", ".svg"}
        return [
            f"{STATIC_SEED_IMAGE_PREFIX}/{path.name}"
            for path in image_dir.iterdir()
            if path.is_file() and path.suffix.lower() in allowed
        ]

    def _tokens(self, value):
        return {token for token in re.split(r"[^a-z0-9]+", value.lower()) if token}

    def _image_score(self, image_path, product_name, category_name, noun):
        image_name = Path(image_path).stem.lower()
        image_tokens = self._tokens(image_name)
        product_tokens = self._tokens(product_name)
        noun_tokens = self._tokens(noun)
        category_tokens = self._tokens(category_name)

        score = 0
        score += 10 * len(image_tokens & noun_tokens)
        score += 5 * len(image_tokens & product_tokens)
        score += 2 * len(image_tokens & category_tokens)

        for keyword in CATEGORY_IMAGE_KEYWORDS.get(category_name, []):
            keyword_tokens = self._tokens(keyword)
            if keyword_tokens and keyword_tokens <= image_tokens:
                score += 3

        if image_name.startswith("download"):
            score -= 2

        return score

    def _matching_static_seed_image(self, static_seed_images, image_rng, product_name, category_name, noun):
        scored_images = [
            (
                self._image_score(image_path, product_name, category_name, noun),
                image_path,
            )
            for image_path in static_seed_images
        ]
        best_score = max(score for score, _image_path in scored_images)

        if best_score > 0:
            best_matches = [
                image_path
                for score, image_path in scored_images
                if score == best_score
            ]
            return image_rng.choice(best_matches)

        category_matches = [
            image_path
            for image_path in static_seed_images
            if any(
                self._tokens(keyword) <= self._tokens(Path(image_path).stem)
                for keyword in CATEGORY_IMAGE_KEYWORDS.get(category_name, [])
            )
        ]
        if category_matches:
            return image_rng.choice(category_matches)

        return image_rng.choice(static_seed_images)

    def _normalize_static_seed_images(self, static_seed_images):
        static_by_name = {Path(image_path).name: image_path for image_path in static_seed_images}
        normalized = 0

        for product in Product.objects.exclude(image=""):
            image_name = product.image.name
            if image_name.startswith(STATIC_SEED_IMAGE_PREFIX):
                continue

            static_image = static_by_name.get(Path(image_name).name)
            if static_image:
                product.image = static_image
                product.save(update_fields=["image"])
                normalized += 1

        return normalized

    def handle(self, *args, **options):
        count = options["count"]
        if count <= 0:
            raise CommandError("--count must be greater than 0")

        seed = options["seed"]
        catalog_rng = random.Random(seed)
        image_rng = random.Random(seed + 9973)
        replace = options["replace"]
        download_images = options["download_images"]
        width = options["image_width"]
        height = options["image_height"]
        timeout = options["timeout"]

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
        images_set = 0
        image_failures = 0
        category_created = 0
        images_normalized = 0

        static_seed_images = self._static_seed_images()
        local_images = self._existing_local_images()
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

                if download_images:
                    try:
                        filename, content = self._download_image(name, width, height, timeout)
                        product.image.save(filename, content, save=True)
                        images_set += 1
                    except (HTTPError, URLError, TimeoutError, OSError) as exc:
                        image_failures += 1
                        self.stderr.write(f"Image failed for '{name}': {exc}")
                elif static_seed_images:
                    product.image = self._matching_static_seed_image(
                        static_seed_images=static_seed_images,
                        image_rng=image_rng,
                        product_name=name,
                        category_name=category_name,
                        noun=noun,
                    )
                    product.save(update_fields=["image"])
                    images_set += 1
                elif local_images and not product.image:
                    chosen = image_rng.choice(local_images)
                    product.image = f"products/{chosen.name}"
                    product.save(update_fields=["image"])
                    images_set += 1

                if item_number % 10 == 0:
                    self.stdout.write(f"{category_name}: processed {item_number + 1}/{target}")

        if static_seed_images:
            images_normalized = self._normalize_static_seed_images(static_seed_images)

        self.stdout.write(
            self.style.SUCCESS(
                "Catalog seed complete. "
                f"products_created={created}, products_updated={updated}, "
                f"categories_created={category_created}, images_set={images_set}, "
                f"images_normalized={images_normalized}, "
                f"image_failures={image_failures}"
            )
        )
