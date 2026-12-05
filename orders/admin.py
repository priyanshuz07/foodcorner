from django.contrib import admin, messages
from django.utils.html import format_html

from .models import Category, FoodItem, Order, OrderItem


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "sort_order")
    list_editable = ("sort_order",)
    prepopulated_fields = {"slug": ("name",)}


@admin.register(FoodItem)
class FoodItemAdmin(admin.ModelAdmin):
    list_display = ("thumb", "name", "category", "price", "is_veg", "is_available", "is_featured")
    list_display_links = ("thumb", "name")
    list_editable = ("price", "is_available", "is_featured")
    list_filter = ("category", "is_veg", "is_available")
    search_fields = ("name", "description")
    prepopulated_fields = {"slug": ("name",)}

    @admin.display(description="")
    def thumb(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="width:44px;height:44px;object-fit:cover;border-radius:50%">', obj.image.url)
        return "-"


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    can_delete = False
    fields = ("name", "unit_price", "quantity", "line_total")
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("number", "user", "full_name", "phone", "total", "status", "created_at")
    list_editable = ("status",)
    list_filter = ("status", "created_at")
    search_fields = ("id", "user__username", "full_name", "phone")
    date_hierarchy = "created_at"
    inlines = [OrderItemInline]
    # Admins update the status only; the money and address are fixed at checkout.
    readonly_fields = (
        "number", "user", "full_name", "phone", "address_line", "city", "pincode", "notes",
        "payment_method", "subtotal", "delivery_fee", "total", "created_at", "updated_at",
    )
    fields = ("number", "status") + readonly_fields[1:]
    actions = ["mark_confirmed", "mark_preparing", "mark_out_for_delivery", "mark_delivered", "mark_cancelled"]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def _set_status(self, request, queryset, status):
        updated = queryset.update(status=status)
        self.message_user(request, f"{updated} order(s) updated.", messages.SUCCESS)

    @admin.action(description="Mark selected orders as Confirmed")
    def mark_confirmed(self, request, queryset):
        self._set_status(request, queryset, Order.Status.CONFIRMED)

    @admin.action(description="Mark selected orders as Being prepared")
    def mark_preparing(self, request, queryset):
        self._set_status(request, queryset, Order.Status.PREPARING)

    @admin.action(description="Mark selected orders as Out for delivery")
    def mark_out_for_delivery(self, request, queryset):
        self._set_status(request, queryset, Order.Status.OUT_FOR_DELIVERY)

    @admin.action(description="Mark selected orders as Delivered")
    def mark_delivered(self, request, queryset):
        self._set_status(request, queryset, Order.Status.DELIVERED)

    @admin.action(description="Mark selected orders as Cancelled")
    def mark_cancelled(self, request, queryset):
        self._set_status(request, queryset, Order.Status.CANCELLED)
