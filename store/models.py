from django.db import models
from django.templatetags.static import static


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)  # category name (e.g., "Electronics")

    class Meta:
        verbose_name_plural = "Categories"  # better naming in admin

    def __str__(self):
        return self.name


class Product(models.Model):
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,   # keeps product even if category deleted
        null=True,
        blank=True,
        related_name="products"      # lets you do category.products.all()
    )
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.PositiveIntegerField(default=0)
    image = models.ImageField(upload_to='products/', blank=True, null=True)
    image_url = models.URLField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def legacy_image_url(self):
        if not self.image:
            return ""
        image_name = self.image.name
        if image_name.startswith("store/seed_products/"):
            return static(image_name)
        return self.image.url

    def __str__(self):
        return self.name
