from datetime import date

from django import forms
from django.db import transaction
from django.utils.dates import MONTHS

from movies.models import Movie
from .models import TobiReview


class ReviewForm(forms.ModelForm):
    """Edits an existing review. The movie itself stays fixed."""

    # Together these fill in watched_on. The day can be left out.
    watched_month = forms.TypedChoiceField(
        choices=[('', 'Choose a month'), *MONTHS.items()],
        coerce=int, empty_value=None, required=False, label='Month watched')
    watched_year = forms.IntegerField(
        min_value=1900, max_value=2100, required=False, label='Year')
    watched_day = forms.TypedChoiceField(
        choices=[('', '-'), *((day, day) for day in range(1, 32))],
        coerce=int, empty_value=None, required=False, label='Day (optional)')

    class Meta:
        model = TobiReview
        fields = ['headline', 'rating', 'body']
        widgets = {
            'body': forms.Textarea(attrs={'rows': 14}),
        }

    def __init__(self, *args, publish=False, **kwargs):
        super().__init__(*args, **kwargs)
        # Set before validation so TobiReview.clean() knows which rules apply.
        self.instance.is_published = publish
        watched_on = self.instance.watched_on
        if watched_on:
            self.initial['watched_month'] = watched_on.month
            self.initial['watched_year'] = watched_on.year
            if self.instance.watched_day_known:
                self.initial['watched_day'] = watched_on.day
        for field in self.fields.values():
            is_select = isinstance(field.widget, forms.Select)
            field.widget.attrs['class'] = 'form-select' if is_select else 'form-control'

    def clean(self):
        cleaned = super().clean()
        names = ('watched_month', 'watched_year', 'watched_day')
        if set(names) & set(self.errors):
            return cleaned
        month, year, day = (cleaned.get(name) for name in names)
        if not (month or year or day):
            self.instance.watched_on = None
        elif not month:
            self.add_error('watched_month', 'Pick the month too.')
        elif not year:
            self.add_error('watched_year', 'Add the year too.')
        else:
            try:
                self.instance.watched_on = date(year, month, day or 1)
            except ValueError:
                self.add_error('watched_day', "That month doesn't have this day.")
        # False only for a month without a day.
        self.instance.watched_day_known = bool(day) or not month
        return cleaned


class NewReviewForm(ReviewForm):
    """Starts a review, for a movie in the store or one added on the spot."""

    movie = forms.ModelChoiceField(
        queryset=Movie.objects.none(), required=False,
        label='Movie', empty_label='Choose a movie')
    new_name = forms.CharField(max_length=255, required=False, label='Title')
    new_description = forms.CharField(
        required=False, label='Short description',
        widget=forms.Textarea(attrs={'rows': 2}))
    new_price = forms.IntegerField(
        min_value=1, required=False, initial=7, label='Store price ($)')
    new_image = forms.ImageField(required=False, label='Poster')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['movie'].queryset = (
            Movie.objects.filter(tobi_review=None).order_by('name'))
        self.fields['movie'].label_from_instance = lambda movie: movie.name

    def clean(self):
        cleaned = super().clean()
        movie, new_name = cleaned.get('movie'), cleaned.get('new_name')
        if movie and new_name:
            self.add_error('new_name', 'Pick a movie above or add a new one, not both.')
        elif new_name:
            if Movie.objects.filter(name__iexact=new_name).exists():
                self.add_error('new_name', 'This movie is already in the store.')
            for name in ('new_description', 'new_price', 'new_image'):
                if not cleaned.get(name) and name not in self.errors:
                    self.add_error(name, 'A new movie needs this.')
        elif not movie and not {'movie', 'new_name'} & set(self.errors):
            self.add_error('movie', 'Pick a movie, or add a new one below.')
        return cleaned

    # Both rows are saved, or neither is.
    @transaction.atomic
    def save(self, commit=True):
        data = self.cleaned_data
        self.instance.movie = data['movie'] or Movie.objects.create(
            name=data['new_name'], description=data['new_description'],
            price=data['new_price'], image=data['new_image'])
        return super().save(commit)
