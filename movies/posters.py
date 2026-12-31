"""Small copies of the movie posters.

Uploaded posters can be 10 MB each, far bigger than any page shows them. Pages
use these copies instead. The originals are never changed.
"""
import os
import tempfile
from pathlib import Path

from django.conf import settings
from django.urls import reverse
from PIL import Image, ImageOps

# Twice the size posters are shown at, so they stay sharp on phones and laptops.
MAX_SIZE = (900, 900)
# Posters lighter than this are used as they are.
LIGHT_ENOUGH = 100 * 1024
FOLDER = 'posters'


def _small_name(movie):
    return f'{Path(movie.image.name).name}.webp'


def _small_path(movie):
    return Path(settings.MEDIA_ROOT) / FOLDER / _small_name(movie)


def _small_url(movie):
    return f'{settings.MEDIA_URL}{FOLDER}/{_small_name(movie)}'


def _small_is_ready(movie):
    try:
        return _small_path(movie).stat().st_mtime >= os.path.getmtime(movie.image.path)
    except OSError:
        return False


def poster_url(movie):
    """The address a page should use for this movie's poster."""
    if not movie.image:
        return ''
    try:
        if movie.image.size <= LIGHT_ENOUGH:
            return movie.image.url
    except OSError:
        return movie.image.url
    if _small_is_ready(movie):
        return _small_url(movie)
    # Not made yet. This address makes it, so the page itself never has to wait.
    return reverse('movies.poster', args=[movie.id])


def make_small_poster(movie):
    """Makes the small copy, unless there already is one. Returns its address."""
    if _small_is_ready(movie):
        return _small_url(movie)
    path = _small_path(movie)
    path.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(movie.image.path) as image:
        # A CMYK color profile would be wrong once the picture is RGB.
        profile = None if image.mode == 'CMYK' else image.info.get('icc_profile')
        image.thumbnail(MAX_SIZE)
        small = ImageOps.exif_transpose(image)
        small = small.convert('RGBA' if small.has_transparency_data else 'RGB')
    # Write to the side first, so nobody is ever sent half a picture.
    handle, unfinished = tempfile.mkstemp(dir=path.parent, suffix='.tmp')
    try:
        with os.fdopen(handle, 'wb') as file:
            small.save(file, 'WEBP', quality=80, icc_profile=profile)
        # Temporary files are private. The web server has to be able to read this one.
        os.chmod(unfinished, 0o644)
        os.replace(unfinished, path)
    except BaseException:
        os.unlink(unfinished)
        raise
    return _small_url(movie)
