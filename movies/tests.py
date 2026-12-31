import io
import os
import tempfile
from pathlib import Path

from django.core.files.base import ContentFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .models import Movie
from .posters import poster_url


def picture(size, kind='PNG', mode='RGB', noisy=True):
    image = Image.effect_noise(size, 80) if noisy else Image.new('L', size)
    file = io.BytesIO()
    image.convert(mode).save(file, kind)
    return file.getvalue()


class SmallPosterTests(TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        settings = override_settings(MEDIA_ROOT=folder.name)
        settings.enable()
        self.addCleanup(settings.disable)
        self.media = Path(folder.name)

    def add_movie(self, content, name='big.png'):
        movie = Movie(name='Dune', price=5, description='Sand')
        movie.image.save(name, ContentFile(content))
        return movie

    def test_big_poster_gets_a_small_copy(self):
        original = picture((1200, 1800))
        movie = self.add_movie(original)
        address = reverse('movies.poster', args=[movie.id])
        self.assertContains(self.client.get(reverse('movies.index')), f'src="{address}"')

        self.assertRedirects(self.client.get(address), '/media/posters/big.png.webp',
            fetch_redirect_response=False)
        small = self.media / 'posters' / 'big.png.webp'
        with Image.open(small) as image:
            self.assertEqual(image.size, (600, 900))
        self.assertEqual(small.stat().st_mode & 0o777, 0o644)
        self.assertEqual(os.listdir(small.parent), ['big.png.webp'])
        self.assertEqual(Path(movie.image.path).read_bytes(), original)

        # From now on, pages point straight at the copy.
        for page in (reverse('movies.index'), reverse('movies.show', args=[movie.id])):
            self.assertContains(self.client.get(page), 'src="/media/posters/big.png.webp"')

    def test_see_through_and_print_color_posters_work(self):
        for mode, kind, name in (('RGBA', 'PNG', 'clear.png'), ('CMYK', 'JPEG', 'print.jpg')):
            with self.subTest(mode):
                movie = self.add_movie(picture((1200, 1800), kind, mode), name)
                self.client.get(reverse('movies.poster', args=[movie.id]))
                self.assertEqual(poster_url(movie), f'/media/posters/{name}.webp')

    def test_light_poster_is_used_as_it_is(self):
        movie = self.add_movie(picture((260, 385), noisy=False))
        self.assertEqual(poster_url(movie), movie.image.url)

    def test_broken_poster_falls_back_to_the_original(self):
        movie = self.add_movie(b'not a picture' * 10000)
        with self.assertLogs('movies.views', 'ERROR'):
            response = self.client.get(reverse('movies.poster', args=[movie.id]))
        self.assertRedirects(response, movie.image.url, fetch_redirect_response=False)

    def test_missing_file_does_not_break_the_page(self):
        movie = self.add_movie(picture((1200, 1800)))
        os.unlink(movie.image.path)
        self.assertContains(self.client.get(reverse('movies.index')), movie.image.url)
