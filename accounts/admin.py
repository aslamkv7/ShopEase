from django.contrib import admin
from .models import Customer
from orders.models import Order

# Inline admin to show orders inside Customer
class OrderInline(admin.TabularInline):
    model = Order
    extra = 0  # don’t show empty extra rows
    readonly_fields = ('total_amount', 'created_at', 'status')
    can_delete = False
    show_change_link = True  # allows admin to click and edit the order in orders app

# Customer admin
@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'phone', 'address')  # example fields
    inlines = [OrderInline]  # attach the inline
