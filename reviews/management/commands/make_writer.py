from django.contrib.auth.models import Group, Permission, User
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'Lets an account write, edit and publish reviews, without admin access.'

    def add_arguments(self, parser):
        parser.add_argument('username')

    def handle(self, *args, **options):
        username = options['username']
        user = User.objects.filter(username=username).first()
        if user is None:
            raise CommandError(f'No account called "{username}". Sign up on the site first.')
        writers, _ = Group.objects.get_or_create(name='Writer')
        writers.permissions.set(Permission.objects.filter(
            content_type__app_label='reviews', content_type__model='tobireview'))
        user.groups.add(writers)
        self.stdout.write(self.style.SUCCESS(f'{username} can now write reviews'))
