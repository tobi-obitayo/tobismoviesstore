from django import template
from django.utils.html import format_html, format_html_join

from reviews.models import RATING_SCALE

register = template.Library()


@register.filter
def stars(rating):
    """Turns 3.5 into three full stars, one half star and one empty star."""
    if rating is None:
        return ''
    rating = float(rating)
    icons = []
    for position in range(1, 6):
        if rating >= position:
            icons.append('fas fa-star')
        elif rating >= position - 0.5:
            icons.append('fas fa-star-half-alt')
        else:
            icons.append('far fa-star')
    return format_html('<span class="stars" role="img" aria-label="{} out of 5 stars">{}</span>',
        f'{rating:g}', format_html_join('', '<i class="{}"></i>', ((i,) for i in icons)))


@register.inclusion_tag('reviews/_scale.html')
def rating_scale(rating=None):
    """The full scale, or one review's place on it when given a rating."""
    return {
        'rating': rating,
        'steps': [{
            'value': value,
            'label': f'{float(value):g}',
            'meaning': meaning,
            'whole': value == int(value),
            'filled': rating is None or value <= rating,
            'current': value == rating,
        } for value, meaning in RATING_SCALE],
    }
