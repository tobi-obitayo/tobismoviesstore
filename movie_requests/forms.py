# movie_requests/forms.py
from django import forms
from .models import MoviePetition

class MoviePetitionForm(forms.ModelForm):
    class Meta:
        model = MoviePetition
        fields = ['title', 'description']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter the movie you want reviewed'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 5,
                'placeholder': 'Provide details about the movie, why I should watch it, genre, year, etc.'
            })
        }
        labels = {
            'title': 'Movie Title',
            'description': 'Why should I watch it?'
        }
        help_texts = {
            'title': 'The name of the movie you want me to review',
            'description': 'Tell me and the other voters what makes it worth watching'
        }