from django.shortcuts import render, get_object_or_404
from .models import Product, Category


def home(request):
    """Display homepage with few products."""
    products = Product.objects.all()[:4]  # show first 4 products
    return render(request, 'store/home.html', {'products': products})


def product_list(request):
    products = Product.objects.all()
    return render(request, 'store/product_list.html', {'products': products})


def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)
    return render(request, 'store/product_detail.html', {'product': product})


def category_list(request):
    categories = Category.objects.all()
    return render(request, 'store/category_list.html', {'categories': categories})


def category_products(request, category_id):
    category = get_object_or_404(Category, pk=category_id)
    products = Product.objects.filter(category=category)
    return render(request, 'store/category_products.html', {
        'category': category,
        'products': products
    })
    
def about(request):
    return render(request, 'store/about.html')

def contact(request):
    return render(request, 'store/contact.html')
