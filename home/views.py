from django.shortcuts import render
from reviews.models import TobiReview

# Create your views here.
def index(request):
    template_data = {}
    template_data['title'] = 'Home'
    template_data['reviews'] = TobiReview.objects.filter(
        is_published=True).select_related('movie')[:4]
    return render(request, 'home/index.html',
                {'template_data': template_data})

def about(request):
    template_data = {}
    template_data['title'] = 'About'
    return render(request, 
                    'home/about.html',
                {'template_data': template_data})
