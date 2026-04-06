from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_POST
from decimal import Decimal, InvalidOperation
from store.models import Product
from .models import Order, OrderItem
from accounts.models import Customer


def _as_decimal(value, default="0.00"):
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return Decimal(default)


def _as_int(value, default=0):
    try:
        return max(int(value), 0)
    except (TypeError, ValueError):
        return default


# Cart (session-based)
def cart(request):
    cart = request.session.get('cart', {})
    product_ids = cart.keys()
    products = Product.objects.filter(id__in=product_ids)
    cart_items = []

    for product in products:
        item = cart.get(str(product.id), {})
        quantity = _as_int(item.get('quantity', 0))
        price = _as_decimal(item.get('price', product.price))
        cart_items.append({
            'product': product,
            'quantity': quantity,
            'price': price,
            'total': price * quantity,
        })

    total_amount = sum((item['total'] for item in cart_items), Decimal("0.00"))

    return render(request, 'orders/cart.html', {
        'cart_items': cart_items,
        'total_amount': total_amount
    })


# Add to cart
@require_POST
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    cart = request.session.get('cart', {})

    if str(product_id) in cart:
        cart[str(product_id)]['quantity'] = _as_int(cart[str(product_id)].get('quantity', 0)) + 1
    else:
        cart[str(product_id)] = {
            'name': product.name,
            'quantity': 1,
            'price': str(product.price),
        }

    request.session['cart'] = cart
    request.session.modified = True

    messages.success(request, f"Added {product.name} to cart!")
    return redirect("orders:cart")


# Checkout
@login_required
def checkout(request):
    customer, _ = Customer.objects.get_or_create(user=request.user)

    cart = request.session.get('cart', {})
    if not cart:
        messages.warning(request, "Your cart is empty!")
        return redirect("orders:cart")

    products = Product.objects.filter(id__in=cart.keys())

    if request.method == "POST":
        total_amount = Decimal("0.00")
        order = Order.objects.create(customer=customer, total_amount=Decimal("0.00"))

        for product in products:
            item = cart[str(product.id)]
            quantity = _as_int(item.get("quantity", 0))
            if quantity <= 0:
                continue
            price = _as_decimal(item.get("price", product.price))
            total_amount += price * quantity

            OrderItem.objects.create(
                order=order,
                product=product,
                quantity=quantity,
                price=price
            )

        order.total_amount = total_amount
        order.save()

        # Clear session cart
        request.session["cart"] = {}
        messages.success(request, "Your order has been placed!")
        return redirect("orders:my_orders")

    return render(request, "orders/checkout.html", {"products": products})


# My Orders
@login_required
def my_orders(request):
    customer, created = Customer.objects.get_or_create(user=request.user)
    orders = Order.objects.filter(customer=customer).order_by('-created_at')
    return render(request, 'orders/my_orders.html', {'orders': orders})
