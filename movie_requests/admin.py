# movie_requests/admin.py
from django.contrib import admin
from .models import MoviePetition, PetitionVote

class PetitionVoteInline(admin.TabularInline):
    model = PetitionVote
    extra = 0
    readonly_fields = ('user', 'vote_type', 'created_at')

@admin.register(MoviePetition)
class MoviePetitionAdmin(admin.ModelAdmin):
    list_display = ('title', 'requested_by', 'yes_votes_count', 'no_votes_count', 'total_votes', 'is_active', 'created_at')
    list_filter = ('is_active', 'created_at', 'requested_by')
    search_fields = ('title', 'description', 'requested_by__username')
    readonly_fields = ('created_at', 'yes_votes_count', 'no_votes_count', 'total_votes')
    inlines = [PetitionVoteInline]
    
    def yes_votes_count(self, obj):
        return obj.yes_votes_count
    yes_votes_count.short_description = 'Yes Votes'
    
    def no_votes_count(self, obj):
        return obj.no_votes_count
    no_votes_count.short_description = 'No Votes'
    
    def total_votes(self, obj):
        return obj.total_votes
    total_votes.short_description = 'Total Votes'

@admin.register(PetitionVote)
class PetitionVoteAdmin(admin.ModelAdmin):
    list_display = ('petition', 'user', 'vote_type', 'created_at')
    list_filter = ('vote_type', 'created_at')
    search_fields = ('petition__title', 'user__username')
    readonly_fields = ('created_at',)