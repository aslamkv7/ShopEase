from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Customer
from orders.models import Order


class AccountViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="bob", password="testpass123")
        self.customer = Customer.objects.create(user=self.user)

    def test_logout_route_redirects_to_store_home(self):
        self.client.login(username="bob", password="testpass123")

        response = self.client.post(reverse("logout"))

        self.assertRedirects(response, reverse("store:home"))

    def test_profile_includes_orders_context(self):
        self.client.login(username="bob", password="testpass123")
        Order.objects.create(customer=self.customer, total_amount=Decimal("250.00"), status="paid")

        response = self.client.get(reverse("accounts:profile"))

        self.assertEqual(response.status_code, 200)
        self.assertIn("orders", response.context)
        self.assertEqual(len(response.context["orders"]), 1)
