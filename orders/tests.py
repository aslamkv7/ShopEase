from decimal import Decimal

from django.contrib.admin.sites import AdminSite
from django.contrib.auth.models import User
from django.http import HttpRequest
from django.test import TestCase
from django.urls import reverse

from accounts.models import Customer
from store.models import Category, Product

from .admin import OrderAdmin
from .models import Order


class CartCheckoutTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="alice", password="testpass123")
        self.customer = Customer.objects.create(user=self.user)
        self.category = Category.objects.create(name="Accessories")
        self.product = Product.objects.create(
            category=self.category,
            name="USB Cable",
            price=Decimal("199.99"),
            stock=20,
        )

    def test_add_to_cart_requires_post(self):
        url = reverse("orders:add_to_cart", args=[self.product.id])

        response = self.client.get(url)

        self.assertEqual(response.status_code, 405)

    def test_checkout_uses_decimal_totals(self):
        self.client.login(username="alice", password="testpass123")

        add_url = reverse("orders:add_to_cart", args=[self.product.id])
        self.client.post(add_url)
        self.client.post(add_url)

        response = self.client.post(reverse("orders:checkout"))

        self.assertRedirects(response, reverse("orders:my_orders"))
        order = Order.objects.get(customer=self.customer)
        self.assertEqual(order.total_amount, Decimal("399.98"))


class OrderAdminSearchTests(TestCase):
    def test_order_admin_search_lookup_is_valid(self):
        model_admin = OrderAdmin(Order, AdminSite())
        request = HttpRequest()

        queryset, _ = model_admin.get_search_results(request, Order.objects.all(), "sample")

        self.assertEqual(queryset.count(), 0)
