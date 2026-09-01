from django.core.management.base import BaseCommand
from django.db import connection

from store.models import Product


class Command(BaseCommand):
    help = "Print the product count and database engine in use."

    def handle(self, *args, **options):
        self.stdout.write(
            f"PRODCOUNT: {Product.objects.count()} ENGINE: {connection.settings_dict['ENGINE']}"
        )
