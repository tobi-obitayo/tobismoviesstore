import json
from pathlib import Path

from django.core.files import File
from django.core.management.base import BaseCommand
from django.db import transaction

from movies.models import Movie
from reviews.models import TobiReview

STARTER = Path(__file__).resolve().parents[2] / 'starter'


class Command(BaseCommand):
    help = "Adds the reviews in reviews/starter/reviews.json. Safe to run twice."

    @transaction.atomic
    def handle(self, *args, **options):
        # Oldest first, so the last one in the file shows first on the site.
        for entry in json.loads((STARTER / 'reviews.json').read_text(encoding='utf-8')):
            movie = Movie.objects.filter(name__iexact=entry['movie']).first()
            if movie is None:
                movie = Movie(name=entry['movie'], description=entry['description'],
                    price=entry['price'])
                with open(STARTER / 'posters' / entry['poster'], 'rb') as poster:
                    movie.image.save(entry['poster'], File(poster))
            if TobiReview.objects.filter(movie=movie).exists():
                # Never overwrite something edited on the site.
                self.stdout.write(f'Skipped {movie.name}: already reviewed')
                continue
            review = TobiReview(movie=movie, headline=entry['headline'],
                rating=entry['rating'], body='\n\n'.join(entry['body']), is_published=True)
            review.full_clean()
            review.save()
            self.stdout.write(self.style.SUCCESS(f'Added {movie.name}'))
