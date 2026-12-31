from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils import timezone

from movies.models import Movie


# What each rating means. The rating menu and the scale on the site both use this.
RATING_SCALE = [
    (Decimal('0.5'), 'Avoid it'),
    (Decimal('1.0'), "Really didn't like it"),
    (Decimal('1.5'), 'Struggled to finish it'),
    (Decimal('2.0'), "Didn't work for me"),
    (Decimal('2.5'), 'Mixed feelings'),
    (Decimal('3.0'), 'Good, not great'),
    (Decimal('3.5'), 'Good, with a few issues'),
    (Decimal('4.0'), 'Really liked it'),
    (Decimal('4.5'), 'Loved it'),
    (Decimal('5.0'), 'An all-time favorite'),
]


class TobiReview(models.Model):
    """One of Tobi's own reviews.

    Visitor comments live in movies.Review. These are kept separate because
    they are longer, have a rating, and can be saved as drafts.
    """
    RATING_CHOICES = [
        (value, f'{float(value):g} / 5 - {meaning}')
        for value, meaning in reversed(RATING_SCALE)
    ]

    # PROTECT: a movie can't be deleted from the store while it has a review,
    # so a review is never lost by accident.
    movie = models.OneToOneField(Movie, on_delete=models.PROTECT,
        related_name='tobi_review')
    headline = models.CharField(max_length=120, blank=True)
    rating = models.DecimalField(max_digits=2, decimal_places=1,
        choices=RATING_CHOICES, null=True, blank=True)
    watched_on = models.DateField('date watched', null=True, blank=True)
    # When only the month is known, watched_on is the 1st and this is False.
    watched_day_known = models.BooleanField('show the exact day watched', default=True)
    body = models.TextField('review', blank=True)
    is_published = models.BooleanField('published', default=False)
    published_at = models.DateTimeField(null=True, blank=True, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-published_at', '-updated_at']

    def __str__(self):
        return f"Tobi's review of {self.movie.name}"

    def get_absolute_url(self):
        return reverse('reviews.show', args=[self.id])

    def clean(self):
        # Drafts can be half finished. Published reviews can't.
        if self.is_published:
            errors = {
                field: 'Fill this in before publishing.'
                for field in ('headline', 'rating', 'body')
                if not getattr(self, field)
            }
            if errors:
                raise ValidationError(errors)

    def save(self, *args, **kwargs):
        # Remember the first time it went live, so edits don't reorder the page.
        if self.is_published and self.published_at is None:
            self.published_at = timezone.now()
        super().save(*args, **kwargs)
