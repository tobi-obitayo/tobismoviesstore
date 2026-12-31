import hashlib
from pathlib import Path

from django import template
from django.contrib.staticfiles import finders
from django.templatetags.static import static

register = template.Library()


@register.simple_tag
def versioned_static(path):
    """Like {% static %}, plus a code that changes whenever the file does.

    Browsers keep their own copy of a file until its address changes, so
    without this, returning visitors can see new pages with old styles.
    """
    url = static(path)
    found = finders.find(path)
    if not found:
        return url
    return f'{url}?v={hashlib.md5(Path(found).read_bytes()).hexdigest()[:8]}'
