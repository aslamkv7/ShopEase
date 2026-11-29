import csv
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.text import slugify

from store.models import Category, Product


class Command(BaseCommand):
    help = "Import products from CSV and attach images from a folder or URL."

    def add_arguments(self, parser):
        parser.add_argument("--csv", required=True, help="Path to CSV file.")
        parser.add_argument(
            "--images-dir",
            default="",
            help="Directory containing images. Defaults to CSV file directory.",
        )
        parser.add_argument(
            "--update-existing",
            action="store_true",
            help="Update product if same name already exists.",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Validate and print what would happen without saving.",
        )
        parser.add_argument(
            "--allow-download",
            action="store_true",
            help="Allow downloading images from CSV image_url column.",
        )
        parser.add_argument(
            "--timeout",
            type=int,
            default=20,
            help="Image download timeout in seconds (default: 20).",
        )

    def _download_image(self, image_url, product_name, timeout):
        request = Request(
            image_url,
            headers={"User-Agent": "simple-ecom-importer/1.0"},
        )
        with urlopen(request, timeout=timeout) as response:
            data = response.read()
            parsed = urlparse(image_url)
            suffix = Path(parsed.path).suffix.lower() or ".jpg"
            if suffix not in {".jpg", ".jpeg", ".png", ".webp"}:
                suffix = ".jpg"
            filename = f"{slugify(product_name)[:80] or 'product'}{suffix}"
            return filename, ContentFile(data)

    def _fallback_image_url(self, product_name):
        return f"https://picsum.photos/seed/{slugify(product_name) or 'product'}/1200/1200"

    def handle(self, *args, **options):
        csv_path = Path(options["csv"]).expanduser().resolve()
        if not csv_path.exists():
            raise CommandError(f"CSV not found: {csv_path}")

        images_dir = (
            Path(options["images_dir"]).expanduser().resolve()
            if options["images_dir"]
            else csv_path.parent
        )
        update_existing = options["update_existing"]
        dry_run = options["dry_run"]
        allow_download = options["allow_download"]
        timeout = options["timeout"]

        required_columns = {"name", "price", "stock"}
        created = 0
        updated = 0
        skipped = 0
        failed = 0

        with csv_path.open("r", newline="", encoding="utf-8-sig") as csv_file:
            reader = csv.DictReader(csv_file)
            file_columns = set(reader.fieldnames or [])
            missing_columns = sorted(required_columns - file_columns)
            if missing_columns:
                missing = ", ".join(missing_columns)
                raise CommandError(f"CSV missing required columns: {missing}")

            for row_number, row in enumerate(reader, start=2):
                try:
                    name = (row.get("name") or "").strip()
                    if not name:
                        skipped += 1
                        self.stdout.write(f"Row {row_number}: skipped (empty product name)")
                        continue

                    try:
                        price = Decimal((row.get("price") or "").strip())
                    except (InvalidOperation, AttributeError):
                        raise ValueError("invalid price")

                    try:
                        stock = int((row.get("stock") or "").strip())
                    except (ValueError, TypeError):
                        raise ValueError("invalid stock")

                    if stock < 0:
                        raise ValueError("stock cannot be negative")

                    description = (row.get("description") or "").strip()
                    category_name = (row.get("category") or "").strip()
                    image_name = (row.get("image") or "").strip()
                    image_url = (row.get("image_url") or "").strip()

                    if update_existing:
                        product = Product.objects.filter(name=name).first()
                    else:
                        product = None

                    action = "updated" if product else "created"
                    if not product:
                        product = Product(name=name)

                    if category_name:
                        if dry_run:
                            category = Category(name=category_name)
                        else:
                            category, _ = Category.objects.get_or_create(name=category_name)
                    else:
                        category = None

                    product.category = category
                    product.description = description
                    product.price = price
                    product.stock = stock

                    image_attached = False
                    if image_name:
                        image_path = Path(image_name)
                        if not image_path.is_absolute():
                            image_path = images_dir / image_path
                        if not image_path.exists():
                            raise FileNotFoundError(f"image not found: {image_path}")

                        if not dry_run:
                            media_root = Path(settings.MEDIA_ROOT).resolve()
                            resolved = image_path.resolve()
                            if resolved.is_relative_to(media_root):
                                relative = resolved.relative_to(media_root).as_posix()
                                product.image = relative
                            else:
                                with image_path.open("rb") as image_fp:
                                    product.image.save(image_path.name, File(image_fp), save=False)
                        image_attached = True

                    if image_url and not image_attached:
                        if allow_download:
                            if not dry_run:
                                download_url = image_url
                                try:
                                    filename, content = self._download_image(
                                        image_url=download_url,
                                        product_name=name,
                                        timeout=timeout,
                                    )
                                except HTTPError as exc:
                                    if exc.code == 503 and "source.unsplash.com" in image_url:
                                        download_url = self._fallback_image_url(name)
                                        filename, content = self._download_image(
                                            image_url=download_url,
                                            product_name=name,
                                            timeout=timeout,
                                        )
                                    else:
                                        raise
                                product.image.save(filename, content, save=False)
                        else:
                            self.stdout.write(
                                f"Row {row_number}: image_url skipped (use --allow-download to fetch)"
                            )

                    if not dry_run:
                        with transaction.atomic():
                            product.save()

                    if action == "created":
                        created += 1
                    else:
                        updated += 1

                    self.stdout.write(f"Row {row_number}: {action} '{name}'")
                except (HTTPError, URLError, TimeoutError) as exc:
                    failed += 1
                    self.stderr.write(f"Row {row_number}: failed - image download error: {exc}")
                except Exception as exc:
                    failed += 1
                    self.stderr.write(f"Row {row_number}: failed - {exc}")

        summary = (
            f"Import complete. created={created}, updated={updated}, "
            f"skipped={skipped}, failed={failed}, dry_run={dry_run}"
        )
        self.stdout.write(self.style.SUCCESS(summary))
