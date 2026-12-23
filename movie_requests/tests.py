import json

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import MoviePetition, PetitionVote


class MovieRequestTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user('owner', password='x')
        cls.voter = User.objects.create_user('voter', password='x')
        cls.petition = MoviePetition.objects.create(
            title='Up', description='Balloons', requested_by=cls.owner)

    def vote(self, vote_type):
        return self.client.post(reverse('movie_requests.vote', args=[self.petition.id]),
            json.dumps({'vote_type': vote_type}), content_type='application/json')

    def test_anyone_can_read_requests(self):
        for url in (reverse('movie_requests.index'),
                    reverse('movie_requests.show', args=[self.petition.id])):
            self.assertContains(self.client.get(url), 'Up')

    def test_create_needs_login_and_confirms_on_the_list(self):
        url = reverse('movie_requests.create')
        self.assertRedirects(self.client.get(url), f'/accounts/login/?next={url}')
        self.client.force_login(self.voter)
        response = self.client.post(url, {'title': 'Coco', 'description': 'Music'}, follow=True)
        self.assertContains(response, 'created successfully')
        self.assertEqual(MoviePetition.objects.get(title='Coco').requested_by, self.voter)
        self.assertContains(self.client.get(reverse('movie_requests.my_requests')), 'Coco')

    def test_one_vote_each_and_it_can_change(self):
        self.client.force_login(self.voter)
        self.assertEqual(self.vote('yes').json()['yes_count'], 1)
        data = self.vote('no').json()
        self.assertEqual((data['yes_count'], data['no_count'], data['total_votes']), (0, 1, 1))
        self.assertFalse(self.vote('maybe').json()['success'])
        self.assertEqual(PetitionVote.objects.count(), 1)

    def test_voting_needs_login(self):
        self.assertEqual(self.vote('yes').status_code, 302)
        self.assertEqual(PetitionVote.objects.count(), 0)
