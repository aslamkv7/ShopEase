from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from store.models import Product
from .models import Order, OrderItem
from accounts.models import Customer


# Cart (session-based)
def cart(request):
    cart = request.session.get('cart', {})
    product_ids = cart.keys()
    products = Product.objects.filter(id__in=product_ids)
    cart_items = []

    for product in products:
        item = cart[str(product.id)]
        cart_items.append({
            'product': product,
            'quantity': item['quantity'],
            'price': item['price'],
            'total': item['price'] * item['quantity'],
        })

    total_amount = sum(item['total'] for item in cart_items)

    return render(request, 'orders/cart.html', {
        'cart_items': cart_items,
        'total_amount': total_amount
    })


# Add to cart
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    cart = request.session.get('cart', {})

    if str(product_id) in cart:
        cart[str(product_id)]['quantity'] += 1
    else:
        cart[str(product_id)] = {
            'name': product.name,
            'quantity': 1,
            'price': float(product.price)  # Fixed syntax here
        }

    request.session['cart'] = cart
    request.session.modified = True

    messages.success(request, f"Added {product.name} to cart!")
    return redirect("orders:cart")


# Checkout
@login_required
def checkout(request):
    # Try to get the Customer linked to the logged-in user
    customer = get_object_or_404(Customer, user=request.user)

    cart = request.session.get('cart', {})
    if not cart:
        messages.warning(request, "Your cart is empty!")
        return redirect("orders:cart")

    products = Product.objects.filter(id__in=cart.keys())

    if request.method == "POST":
        total_amount = 0
        order = Order.objects.create(customer=customer, total_amount=0)

        for product in products:
            item = cart[str(product.id)]
            quantity = item["quantity"]
            price = item["price"]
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