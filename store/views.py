from django.shortcuts import render, get_object_or_404
from django.db.models import Count
from .models import Product, Category


def home(request):
    """Display homepage with featured products."""
    products = Product.objects.select_related("category").order_by("-created_at")[:4]
    categories = Category.objects.annotate(product_count=Count("products")).order_by("-product_count", "name")[:8]
    total_products = Product.objects.count()
    total_categories = Category.objects.count()
    return render(
        request,
        "store/home.html",
        {
            "products": products,
            "categories": categories,
            "total_products": total_products,
            "total_categories": total_categories,
        },
    )


def product_list(request):
    categories = Category.objects.annotate(product_count=Count("products")).order_by("name")
    products = Product.objects.select_related("category").all().order_by("-created_at")
    selected_category = None
    selected_category_id = request.GET.get("category")

    if selected_category_id and selected_category_id.isdigit():
        selected_category = get_object_or_404(Category, pk=int(selected_category_id))
        products = products.filter(category=selected_category)

    filtered_products_count = products.count()

    return render(
        request,
        'store/product_list.html',
        {
            'products': products,
            'categories': categories,
            'selected_category': selected_category,
            'total_products': Product.objects.count(),
            'filtered_products_count': filtered_products_count,
        },
    )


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
