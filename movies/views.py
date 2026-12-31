import logging

from django.shortcuts import render, redirect, get_object_or_404

# Create your views here.
from .models import Movie, Review
from .posters import make_small_poster
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.views.decorators.http import require_POST

logger = logging.getLogger(__name__)

def index(request):
    search_term = request.GET.get('search')
    if search_term:
        movies = Movie.objects.filter(name__icontains=search_term)
    else:
        movies = Movie.objects.all()
    # Fetch Tobi's reviews in the same query instead of one query per movie.
    movies = movies.select_related('tobi_review')
    template_data = {}
    template_data['title'] = 'Movies'
    template_data['movies'] = movies
    return render(request, 'movies/index.html',
                  {'template_data': template_data})
def show(request, id):
    movie = get_object_or_404(Movie.objects.select_related('tobi_review'), id=id)
    reviews = Review.objects.filter(movie=movie)
    template_data = {}
    template_data['title'] = movie.name
    template_data['movie'] = movie
    template_data['reviews'] = reviews
    return render(request, 'movies/show.html',
                  {'template_data': template_data})

def poster(request, id):
    """Makes a movie's small poster the first time it's needed. See posters.py."""
    movie = get_object_or_404(Movie, id=id)
    if not movie.image:
        raise Http404
    try:
        return redirect(make_small_poster(movie))
    except Exception:
        # The original is slow, but better than no poster.
        logger.exception('Could not make a small poster for movie %s', movie.id)
        return redirect(movie.image.url)

@login_required
def create_review(request, id):
    if request.method == 'POST' and request.POST['comment']!= '':
        movie = Movie.objects.get(id=id)
        review = Review()
        review.comment = request.POST['comment']
        review.movie = movie
        review.user = request.user
        review.save()
        return redirect('movies.show', id=id)
    else:
        return redirect('movies.show', id=id)

@login_required
def edit_review(request, id, review_id):
    review = get_object_or_404(Review, id=review_id)
    if request.user != review.user:
        return redirect('movies.show', id=id)

    if request.method == 'GET':
        template_data = {}
        template_data['title'] = 'Edit Review'
        template_data['review'] = review
        return render(request, 'movies/edit_review.html', {'template_data': template_data})
    elif request.method == 'POST' and request.POST['comment'] != '':
        review = Review.objects.get(id=review_id)
        review.comment = request.POST['comment']
        review.save()
        return redirect('movies.show', id=id)
    else:
        return redirect('movies.show', id=id)

@login_required
@require_POST
def delete_review(request, id, review_id):
    review = get_object_or_404(Review, id=review_id, user=request.user)
    review.delete()
    return redirect('movies.show', id=id)