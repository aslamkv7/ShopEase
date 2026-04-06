from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from .models import Category, Product


class CategoryViewTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name="Electronics")
        self.other_category = Category.objects.create(name="Fashion")
        self.product = Product.objects.create(
            category=self.category,
            name="Wireless Mouse",
            description="Demo product",
            price=Decimal("999.99"),
            stock=5,
        )
        self.other_product = Product.objects.create(
            category=self.other_category,
            name="Denim Jacket",
            description="Demo fashion product",
            price=Decimal("1999.00"),
            stock=8,
        )

    def test_category_list_renders(self):
        response = self.client.get(reverse("store:category_list"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.category.name)

    def test_category_products_renders(self):
        response = self.client.get(reverse("store:category_products", args=[self.category.id]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.product.name)

    def test_product_list_filters_by_category(self):
        url = f"{reverse('store:product_list')}?category={self.category.id}"
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.product.name)
        self.assertNotContains(response, self.other_product.name)
