import tempfile
from pathlib import Path
from unittest.mock import patch

from django.test import SimpleTestCase

from .templatetags.site_tags import versioned_static


class VersionedStaticTests(SimpleTestCase):
    def test_address_changes_only_when_the_file_does(self):
        with tempfile.TemporaryDirectory() as folder:
            css = Path(folder) / 'style.css'
            with patch('home.templatetags.site_tags.finders.find', return_value=str(css)):
                css.write_text('a')
                first = versioned_static('css/style.css')
                self.assertEqual(versioned_static('css/style.css'), first)
                css.write_text('b')
                self.assertNotEqual(versioned_static('css/style.css'), first)

    def test_pages_use_it(self):
        response = self.client.get('/about')
        self.assertContains(response, versioned_static('css/style.css'))
        self.assertRegex(versioned_static('css/style.css'), r'^/static/css/style\.css\?v=\w{8}$')
