from django.contrib import admin
from .models import Order, OrderItem

# Inline admin for OrderItem
class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0  # don't show empty extra rows
    readonly_fields = ('price', 'quantity', 'product')  # make fields read-only if you want
    can_delete = False  # optional: prevent deletion from admin

# Admin for Order
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'customer', 'created_at', 'total_amount', 'status')
    list_filter = ('status', 'created_at')
    search_fields = ('=id', 'customer__user__username', 'customer__user__email', 'status')
    inlines = [OrderItemInline]  # attach the inline
    readonly_fields = ('total_amount', 'created_at')  # optional

# Register models
admin.site.register(Order, OrderAdmin)
