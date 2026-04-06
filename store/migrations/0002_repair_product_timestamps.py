from django.db import migrations, models
from django.utils import timezone


def repair_product_timestamp_columns(apps, schema_editor):
    Product = apps.get_model("store", "Product")
    table = Product._meta.db_table
    connection = schema_editor.connection

    with connection.cursor() as cursor:
        existing_columns = {
            column.name for column in connection.introspection.get_table_description(cursor, table)
        }

    if "created_at" not in existing_columns:
        created_at_field = models.DateTimeField(null=True, blank=True)
        created_at_field.set_attributes_from_name("created_at")
        schema_editor.add_field(Product, created_at_field)

    if "updated_at" not in existing_columns:
        updated_at_field = models.DateTimeField(null=True, blank=True)
        updated_at_field.set_attributes_from_name("updated_at")
        schema_editor.add_field(Product, updated_at_field)

    now = timezone.now()
    Product.objects.filter(created_at__isnull=True).update(created_at=now)
    Product.objects.filter(updated_at__isnull=True).update(updated_at=now)


class Migration(migrations.Migration):
    dependencies = [
        ("store", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(repair_product_timestamp_columns, migrations.RunPython.noop),
    ]
