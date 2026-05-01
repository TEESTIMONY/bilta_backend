from django.contrib import admin

from .models import (
    Announcement,
    Customer,
    MessageTemplate,
    Order,
    OrderItem,
    OrderMessageLog,
    Product,
)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'price', 'enable_design_upload', 'is_active', 'updated_at')
    list_filter = ('category', 'enable_design_upload', 'is_active')
    search_fields = ('title', 'slug', 'description', 'details')
    prepopulated_fields = {'slug': ('title',)}


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'phone', 'email', 'city', 'created_at')
    search_fields = ('full_name', 'phone', 'email', 'city')


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('code', 'customer', 'source', 'status', 'payment_status', 'total_amount', 'amount_paid', 'balance_due', 'created_at')
    list_filter = ('source', 'status', 'payment_status')
    search_fields = ('code', 'customer__full_name', 'customer__phone')
    inlines = [OrderItemInline]


@admin.register(MessageTemplate)
class MessageTemplateAdmin(admin.ModelAdmin):
    list_display = ('name', 'stage', 'is_active', 'updated_at')
    list_filter = ('stage', 'is_active')
    search_fields = ('name', 'body')


@admin.register(OrderMessageLog)
class OrderMessageLogAdmin(admin.ModelAdmin):
    list_display = ('order', 'customer', 'channel', 'stage', 'sent_at')
    list_filter = ('channel', 'stage')
    search_fields = ('order__code', 'customer__full_name', 'message_body')


@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = ('title', 'is_active', 'starts_at', 'ends_at', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('title', 'message')
