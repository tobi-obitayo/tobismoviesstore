from django.contrib import admin

from .models import TobiReview


@admin.register(TobiReview)
class TobiReviewAdmin(admin.ModelAdmin):
    list_display = ('movie', 'headline', 'rating', 'is_published', 'published_at')
    list_filter = ('is_published', 'rating')
    search_fields = ('movie__name', 'headline', 'body')
