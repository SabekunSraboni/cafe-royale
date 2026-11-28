from django.contrib import admin
from django.utils.html import format_html
from .models import CafeTable, MenuItem, CoffeeOrder, OfferEvent

admin.site.site_header = "♛ CAFÉ ROYALE — Admin Control"
admin.site.site_title = "Café Royale Admin"
admin.site.index_title = "Operations & Lounge Overview"


@admin.register(CoffeeOrder)
class CoffeeOrderAdmin(admin.ModelAdmin):
    list_display = (
        'order_code',
        'customer_name',
        'table',
        'brew_details',
        'snacks',
        'status_badge',
        'created_at',
    )
    list_filter = ('status', 'coffee_type', 'table', 'created_at')
    search_fields = ('customer_name', 'coffee_type', 'snacks')
    list_per_page = 15
    actions = ['set_brewing', 'set_ready', 'set_completed']

    @admin.display(description="Order ID")
    def order_code(self, obj):
        return f"#{obj.id:03d}"

    @admin.display(description="Coffee & Milk")
    def brew_details(self, obj):
        return f"{obj.coffee_type} ({obj.milk_type}, {obj.flavor})"

    @admin.display(description="Live Status")
    def status_badge(self, obj):
        styles = {
            'Brewing': ('#FEF3C7', '#92400E', '☕ Brewing'),
            'Ready': ('#DBEAFE', '#1E40AF', '✨ Ready'),
            'Completed': ('#D1FAE5', '#065F46', '✅ Completed'),
        }
        bg, fg, text = styles.get(obj.status, ('#F3F4F6', '#374151', obj.status))
        return format_html(
            '<span style="background:{}; color:{}; padding:4px 11px; border-radius:999px; font-weight:700; font-size:11px; display:inline-block;">{}</span>',
            bg, fg, text
        )

    @admin.action(description="☕ Mark selected as Brewing")
    def set_brewing(self, request, queryset):
        queryset.update(status='Brewing')

    @admin.action(description="✨ Mark selected as Ready")
    def set_ready(self, request, queryset):
        queryset.update(status='Ready')

    @admin.action(description="✅ Mark selected as Completed")
    def set_completed(self, request, queryset):
        queryset.update(status='Completed')


@admin.register(CafeTable)
class CafeTableAdmin(admin.ModelAdmin):
    list_display = ('table_number', 'seats', 'table_status')
    list_filter = ('is_occupied', 'seats')
    actions = ['mark_available', 'mark_reserved']

    @admin.display(description="Availability")
    def table_status(self, obj):
        if obj.is_occupied:
            return format_html(
                '<span style="background:#FEE2E2; color:#991B1B; padding:4px 11px; border-radius:999px; font-weight:700; font-size:11px;">🔴 Reserved</span>'
            )
        return format_html(
            '<span style="background:#D1FAE5; color:#065F46; padding:4px 11px; border-radius:999px; font-weight:700; font-size:11px;">🟢 Available</span>'
        )

    @admin.action(description="🟢 Set selected tables as Available")
    def mark_available(self, request, queryset):
        queryset.update(is_occupied=False)

    @admin.action(description="🔴 Set selected tables as Reserved")
    def mark_reserved(self, request, queryset):
        queryset.update(is_occupied=True)


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ('name', 'price_bdt')
    search_fields = ('name',)

    @admin.display(description="Price")
    def price_bdt(self, obj):
        return f"৳ {obj.price}"


@admin.register(OfferEvent)
class OfferEventAdmin(admin.ModelAdmin):
    list_display = ('title', 'offer_tag')
    list_filter = ('is_live_offer',)

    @admin.display(description="Type")
    def offer_tag(self, obj):
        if obj.is_live_offer:
            return format_html('<span style="color:#B45309; font-weight:700;">♛ Live Offer</span>')
        return format_html('<span style="color:#3D1E10; font-weight:700;">📅 Event</span>')