# movie_requests/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from .models import MoviePetition, PetitionVote
from .forms import MoviePetitionForm
import json

def index(request):
    """Display all active movie petitions"""
    petitions = MoviePetition.objects.filter(is_active=True).order_by('-created_at')
    
    # Get user's votes if authenticated
    user_votes = {}
    if request.user.is_authenticated:
        votes = PetitionVote.objects.filter(user=request.user, petition__in=petitions)
        user_votes = {vote.petition.id: vote.vote_type for vote in votes}
    
    template_data = {
        'title': 'Movie Requests',
        'petitions': petitions,
        'user_votes': user_votes,
    }
    return render(request, 'movie_requests/index.html', {'template_data': template_data})

@login_required
def create(request):
    """Create a new movie petition"""
    if request.method == 'GET':
        form = MoviePetitionForm()
        template_data = {
            'title': 'Create Movie Request',
            'form': form,
        }
        return render(request, 'movie_requests/create.html', {'template_data': template_data})
    
    elif request.method == 'POST':
        form = MoviePetitionForm(request.POST)
        if form.is_valid():
            petition = form.save(commit=False)
            petition.requested_by = request.user
            petition.save()
            messages.success(request, 'Your movie request has been created successfully!')
            return redirect('movie_requests.index')
        else:
            template_data = {
                'title': 'Create Movie Request',
                'form': form,
            }
            return render(request, 'movie_requests/create.html', {'template_data': template_data})

def show(request, id):
    """Display detailed view of a specific petition"""
    petition = get_object_or_404(MoviePetition, id=id, is_active=True)
    
    # Get user's vote if authenticated
    user_vote = None
    if request.user.is_authenticated:
        try:
            user_vote = PetitionVote.objects.get(petition=petition, user=request.user).vote_type
        except PetitionVote.DoesNotExist:
            user_vote = None
    
    template_data = {
        'title': petition.title,
        'petition': petition,
        'user_vote': user_vote,
    }
    return render(request, 'movie_requests/show.html', {'template_data': template_data})

@login_required
def vote(request, id):
    """Handle voting on a petition via AJAX"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Invalid request method'})
    
    try:
        data = json.loads(request.body)
        vote_type = data.get('vote_type')
        
        if vote_type not in ['yes', 'no']:
            return JsonResponse({'success': False, 'error': 'Invalid vote type'})
        
        petition = get_object_or_404(MoviePetition, id=id, is_active=True)
        
        # Check if user already voted
        existing_vote, created = PetitionVote.objects.get_or_create(
            petition=petition,
            user=request.user,
            defaults={'vote_type': vote_type}
        )
        
        if not created:
            # Update existing vote
            existing_vote.vote_type = vote_type
            existing_vote.save()
            message = 'Vote updated successfully!'
        else:
            message = 'Vote recorded successfully!'
        
        return JsonResponse({
            'success': True,
            'message': message,
            'yes_count': petition.yes_votes_count,
            'no_count': petition.no_votes_count,
            'total_votes': petition.total_votes,
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

@login_required
def my_petitions(request):
    """Display petitions created by the current user"""
    petitions = MoviePetition.objects.filter(requested_by=request.user).order_by('-created_at')
    
    template_data = {
        'title': 'My Requests',
        'petitions': petitions,
    }
    return render(request, 'movie_requests/my_requests.html', {'template_data': template_data})