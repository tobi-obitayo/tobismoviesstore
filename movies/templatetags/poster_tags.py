from django import template

from movies import posters

register = template.Library()


@register.filter
def poster_url(movie):
    return posters.poster_url(movie)
