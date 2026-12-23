from django.urls import path
from . import views
urlpatterns = [
    path('', views.index, name='reviews.index'),
    path('write/', views.write, name='reviews.write'),
    path('<int:id>/', views.show, name='reviews.show'),
    path('<int:id>/edit/', views.edit, name='reviews.edit'),
    path('<int:id>/delete/', views.delete, name='reviews.delete'),
]
