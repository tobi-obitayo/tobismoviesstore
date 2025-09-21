from django.contrib import admin
from .models import Order, Item, Feedback

class ItemInline(admin.TabularInline):
    model = Item
    extra = 0
    readonly_fields = ('movie', 'price', 'quantity')

class FeedbackInline(admin.TabularInline):
    model = Feedback
    extra = 0
    readonly_fields = ('user_name', 'feedback_text', 'created_at')

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'total', 'date')
    list_filter = ('date', 'user')
    search_fields = ('user__username', 'id')
    inlines = [ItemInline, FeedbackInline]
    readonly_fields = ('date',)

@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ('id', 'order', 'movie', 'price', 'quantity')
    list_filter = ('order__date', 'movie')
    search_fields = ('order__id', 'movie__name')

@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):
    list_display = ('id', 'get_customer_name', 'order', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('user_name', 'feedback_text', 'order__id')
    readonly_fields = ('created_at',)
    
    def get_customer_name(self, obj):
        return obj.user_name if obj.user_name else "Anonymous"
    get_customer_name.short_description = 'Customer Name'