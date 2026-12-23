# movie_requests/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='movie_requests.index'),
    path('create/', views.create, name='movie_requests.create'),
    path('<int:id>/', views.show, name='movie_requests.show'),
    path('<int:id>/vote/', views.vote, name='movie_requests.vote'),
    path('my-requests/', views.my_petitions, name='movie_requests.my_requests'),
]