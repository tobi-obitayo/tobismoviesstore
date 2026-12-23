from django.contrib.auth.decorators import login_required, permission_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import NewReviewForm, ReviewForm
from .models import TobiReview

CAN_WRITE = 'reviews.change_tobireview'


def writer_required(view):
    """Logged out: go to login. Logged in without permission: 403 page."""
    return login_required(permission_required(CAN_WRITE, raise_exception=True)(view))


def index(request):
    reviews = TobiReview.objects.select_related('movie')
    search_term = request.GET.get('search', '').strip()
    published = reviews.filter(is_published=True)
    if search_term:
        published = published.filter(
            Q(movie__name__icontains=search_term) | Q(headline__icontains=search_term))
    template_data = {}
    template_data['title'] = "Tobi's Reviews"
    template_data['reviews'] = published
    template_data['search_term'] = search_term
    if request.user.has_perm(CAN_WRITE):
        template_data['drafts'] = reviews.filter(is_published=False)
    return render(request, 'reviews/index.html', {'template_data': template_data})


def show(request, id):
    reviews = TobiReview.objects.select_related('movie')
    if not request.user.has_perm(CAN_WRITE):
        reviews = reviews.filter(is_published=True)
    review = get_object_or_404(reviews, id=id)
    template_data = {}
    template_data['title'] = f"{review.movie.name} - Tobi's Review"
    template_data['review'] = review
    return render(request, 'reviews/show.html', {'template_data': template_data})


@writer_required
def write(request):
    return _review_form(request, NewReviewForm, TobiReview(), 'Write a Review')


@writer_required
def edit(request, id):
    review = get_object_or_404(TobiReview, id=id)
    return _review_form(request, ReviewForm, review, f'Edit: {review.movie.name}')


def _review_form(request, form_class, review, title):
    is_live = review.is_published
    if request.method == 'POST':
        publish = request.POST.get('action') == 'publish'
        form = form_class(request.POST, request.FILES, instance=review, publish=publish)
        if form.is_valid():
            return redirect(form.save())
    else:
        form = form_class(instance=review, initial={'movie': request.GET.get('movie')},
            publish=is_live)
    template_data = {}
    template_data['title'] = title
    template_data['form'] = form
    template_data['review'] = review
    template_data['is_live'] = is_live
    return render(request, 'reviews/form.html', {'template_data': template_data})


@writer_required
@require_POST
def delete(request, id):
    get_object_or_404(TobiReview, id=id).delete()
    return redirect('reviews.index')
