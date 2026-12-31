import shutil
import tempfile
from datetime import date, datetime, timezone
from io import BytesIO, StringIO

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import CommandError, call_command
from django.db.models import ProtectedError
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from cart.models import Order
from movies.models import Movie, Review
from .models import TobiReview

MEDIA = tempfile.mkdtemp()


def poster():
    data = BytesIO()
    Image.new('RGB', (2, 3)).save(data, 'PNG')
    return SimpleUploadedFile('poster.png', data.getvalue(), 'image/png')


@override_settings(MEDIA_ROOT=MEDIA)
class ReviewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.tobi = User.objects.create_superuser('boss', password='x')
        cls.visitor = User.objects.create_user('visitor', password='x')
        cls.movie = Movie.objects.create(name='Up', price=7, description='d', image='up.jpg')
        cls.other = Movie.objects.create(name='Jaws', price=5, description='d', image='jaws.jpg')

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)

    def make_review(self, **kwargs):
        values = dict(movie=self.movie, headline='Balloons!', rating='4.5',
            body='A lovely film.', is_published=True)
        return TobiReview.objects.create(**{**values, **kwargs})

    def post_new(self, action='publish', **data):
        values = dict(movie=self.movie.id, headline='Balloons!', rating='4.5',
            body='A lovely film.', new_price=7, action=action)
        return self.client.post(reverse('reviews.write'), {**values, **data})

    # Reading

    def test_published_review_is_public_everywhere(self):
        review = self.make_review()
        for url in (reverse('home.index'), reverse('reviews.index'),
                    review.get_absolute_url(), reverse('movies.show', args=[self.movie.id])):
            self.assertContains(self.client.get(url), 'Balloons!')
        self.assertContains(self.client.get(reverse('movies.index')),
            "Tobi's rating", count=1)

    def test_draft_is_hidden_from_everyone_else(self):
        review = self.make_review(is_published=False)
        for login in (False, True):
            if login:
                self.client.force_login(self.visitor)
            self.assertEqual(self.client.get(review.get_absolute_url()).status_code, 404)
            for url in (reverse('home.index'), reverse('reviews.index'),
                        reverse('movies.show', args=[self.movie.id])):
                self.assertNotContains(self.client.get(url), 'Balloons!')
            self.assertNotContains(self.client.get(reverse('movies.index')), "Tobi's rating")

    def test_draft_is_visible_to_tobi(self):
        review = self.make_review(is_published=False)
        self.client.force_login(self.tobi)
        self.assertContains(self.client.get(review.get_absolute_url()), 'This is a draft')
        self.assertContains(self.client.get(reverse('reviews.index')), 'Keep writing')

    def test_evening_reviews_show_the_eastern_date(self):
        # 2 a.m. UTC on the 24th is still 9 p.m. on the 23rd in New York.
        review = self.make_review(published_at=datetime(2026, 12, 24, 2, tzinfo=timezone.utc))
        self.assertContains(self.client.get(review.get_absolute_url()), 'December 23, 2026')

    def test_search(self):
        self.make_review()
        self.assertContains(self.client.get('/reviews/?search=up'), 'Balloons!')
        self.assertNotContains(self.client.get('/reviews/?search=zzz'), 'Balloons!')

    def test_html_in_a_review_is_escaped(self):
        review = self.make_review(body='<script>bad()</script>')
        self.assertNotContains(self.client.get(review.get_absolute_url()), '<script>bad()')

    def test_rating_scale(self):
        review = self.make_review()
        for url in (reverse('reviews.index'), review.get_absolute_url()):
            self.assertContains(self.client.get(url), 'Loved it')
        # A review's page only marks its own spot.
        self.assertContains(self.client.get(review.get_absolute_url()), 'is-current', count=1)
        self.assertNotContains(self.client.get(reverse('reviews.index')), 'is-current')

    def test_load_reviews_is_safe_to_run_twice(self):
        call_command('load_reviews', stdout=StringIO())
        self.assertEqual(TobiReview.objects.filter(is_published=True).count(), 4)
        TobiReview.objects.filter(movie__name='Treasure Planet').update(headline='Edited')
        call_command('load_reviews', stdout=StringIO())
        self.assertEqual((TobiReview.objects.count(), Movie.objects.count()), (4, 6))
        self.assertTrue(TobiReview.objects.filter(headline='Edited').exists())

    # Who can write

    def test_only_tobi_can_write_edit_and_delete(self):
        review = self.make_review()
        urls = [reverse('reviews.write'), reverse('reviews.edit', args=[review.id]),
                reverse('reviews.delete', args=[review.id])]
        for url in urls:
            self.assertRedirects(self.client.post(url), f'/accounts/login/?next={url}')
        self.client.force_login(self.visitor)
        for url in urls:
            self.assertEqual(self.client.post(url).status_code, 403)
        self.assertNotContains(self.client.get(reverse('reviews.index')), 'Write a review')
        self.assertTrue(TobiReview.objects.filter(id=review.id).exists())

    # Writing

    def test_publish(self):
        self.client.force_login(self.tobi)
        self.assertRedirects(self.post_new(), TobiReview.objects.get().get_absolute_url())
        review = TobiReview.objects.get()
        self.assertTrue(review.is_published)
        self.assertIsNotNone(review.published_at)

    def test_unfinished_review_can_be_a_draft_but_not_published(self):
        self.client.force_login(self.tobi)
        self.assertContains(self.post_new(body='', rating=''), 'Fill this in before publishing.', count=2)
        self.assertFalse(TobiReview.objects.exists())
        self.post_new(action='draft', body='', rating='')
        self.assertFalse(TobiReview.objects.get().is_published)

    def test_edit_keeps_rating_selected_and_publish_date(self):
        review = self.make_review(rating='5.0')
        first_published = review.published_at
        self.client.force_login(self.tobi)
        url = reverse('reviews.edit', args=[review.id])
        self.assertContains(self.client.get(url), '<option value="5.0" selected>5 / 5 - An all-time favorite</option>', html=True)
        self.client.post(url, dict(headline='New', rating='5.0', body='b', action='publish'))
        review.refresh_from_db()
        self.assertEqual((review.headline, review.published_at), ('New', first_published))
        self.client.post(url, dict(headline='New', rating='5.0', body='b', action='draft'))
        review.refresh_from_db()
        self.assertFalse(review.is_published)

    def test_watched_date_can_be_just_a_month(self):
        self.client.force_login(self.tobi)
        self.post_new(watched_month=3, watched_year=2026)
        review = TobiReview.objects.get()
        self.assertContains(self.client.get(review.get_absolute_url()), 'Watched March 2026')
        # Editing shows the month and leaves the day empty.
        url = reverse('reviews.edit', args=[review.id])
        form = self.client.get(url).context['template_data']['form']
        self.assertEqual([form[name].value() for name in
            ('watched_month', 'watched_year', 'watched_day')], [3, 2026, None])
        data = dict(headline='h', rating='4.0', body='b', action='publish')
        self.client.post(url, {**data, 'watched_month': 3, 'watched_year': 2026, 'watched_day': 14})
        self.assertContains(self.client.get(review.get_absolute_url()), 'Watched March 14, 2026')
        self.assertEqual(self.client.get(url).context['template_data']['form']['watched_day'].value(), 14)
        self.client.post(url, data)
        review.refresh_from_db()
        self.assertIsNone(review.watched_on)

    def test_watched_date_mistakes(self):
        self.client.force_login(self.tobi)
        self.assertContains(self.post_new(watched_month=3), 'Add the year too.')
        self.assertContains(self.post_new(watched_year=2026), 'Pick the month too.')
        self.assertContains(self.post_new(watched_month=2, watched_year=2026, watched_day=30),
            'have this day.')
        self.assertFalse(TobiReview.objects.exists())

    def test_older_reviews_keep_their_exact_day(self):
        review = self.make_review(watched_on=date(2026, 3, 14))
        self.assertContains(self.client.get(review.get_absolute_url()), 'Watched March 14, 2026')

    def test_add_new_movie_while_writing(self):
        self.client.force_login(self.tobi)
        self.post_new(movie='', new_name='Coco', new_description='Music.', new_image=poster())
        movie = Movie.objects.get(name='Coco')
        self.assertEqual((movie.price, movie.tobi_review.headline), (7, 'Balloons!'))

    def test_new_movie_mistakes_save_nothing(self):
        self.client.force_login(self.tobi)
        self.assertContains(self.post_new(movie=''), 'Pick a movie, or add')
        self.assertContains(self.post_new(movie='', new_name='Coco'), 'A new movie needs this.')
        self.assertContains(self.post_new(movie='', new_name='jaws'), 'already in the store')
        self.assertContains(self.post_new(new_name='Coco'), 'not both')
        self.assertEqual((Movie.objects.count(), TobiReview.objects.count()), (2, 0))

    def test_reviewed_movie_is_not_offered_again(self):
        self.make_review()
        self.client.force_login(self.tobi)
        self.assertEqual(self.post_new().status_code, 200)
        self.assertEqual(TobiReview.objects.count(), 1)

    def test_delete_review_keeps_movie_and_movie_is_protected(self):
        review = self.make_review()
        with self.assertRaises(ProtectedError):
            self.movie.delete()
        self.client.force_login(self.tobi)
        self.client.post(reverse('reviews.delete', args=[review.id]))
        self.assertFalse(TobiReview.objects.exists())
        self.assertTrue(Movie.objects.filter(id=self.movie.id).exists())

    # The original store

    def test_store_still_works(self):
        self.make_review()
        self.client.force_login(self.visitor)
        self.client.post(reverse('cart.add', args=[self.movie.id]), {'quantity': 2})
        self.assertContains(self.client.get(reverse('cart.index')), '$14')
        self.client.get(reverse('cart.purchase'))
        self.assertFalse(Order.objects.exists())
        self.client.post(reverse('cart.purchase'))
        self.assertEqual(Order.objects.get().total, 14)
        self.assertContains(self.client.get(reverse('accounts.orders')), 'Up')
        self.client.post(reverse('movies.create_review', args=[self.movie.id]), {'comment': 'nice'})
        self.assertEqual(Review.objects.get().comment, 'nice')
        self.assertContains(self.client.get(reverse('movies.show', args=[self.movie.id])), 'nice')
        self.assertEqual(self.client.get(reverse('movies.show', args=[999])).status_code, 404)

    # Roles

    def test_writer_can_review_but_not_use_admin(self):
        call_command('make_writer', 'visitor', stdout=StringIO())
        self.client.force_login(self.visitor)
        self.assertContains(self.client.get(reverse('reviews.index')), 'Write a review')
        self.post_new(action='draft', headline='Draft one')
        review = TobiReview.objects.get()
        self.assertContains(self.client.get(review.get_absolute_url()), 'Draft one')
        self.client.post(reverse('reviews.edit', args=[review.id]),
            dict(headline='Live', rating='4.0', body='b', action='publish'))
        review.refresh_from_db()
        self.assertTrue(review.is_published)
        self.assertEqual(self.client.get('/admin/').status_code, 302)
        self.client.post(reverse('reviews.delete', args=[review.id]))
        self.assertFalse(TobiReview.objects.exists())

    def test_make_writer_needs_a_real_account(self):
        with self.assertRaisesMessage(CommandError, 'No account called "nobody"'):
            call_command('make_writer', 'nobody', stdout=StringIO())

    def test_members_can_only_delete_their_own_comments(self):
        mine = Review.objects.create(movie=self.movie, user=self.visitor, comment='mine')
        other = Review.objects.create(movie=self.movie, user=self.tobi, comment='other')
        self.client.force_login(self.visitor)
        def url(comment):
            return reverse('movies.delete_review', args=[self.movie.id, comment.id])
        self.assertEqual(self.client.get(url(mine)).status_code, 405)
        self.assertEqual(self.client.post(url(other)).status_code, 404)
        self.client.post(url(mine))
        self.assertEqual(list(Review.objects.all()), [other])
