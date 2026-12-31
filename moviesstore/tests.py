import os
import subprocess
import tempfile
from unittest.mock import patch

from django.test import Client, SimpleTestCase, override_settings


class DeployTests(SimpleTestCase):
    def setUp(self):
        wsgi = tempfile.NamedTemporaryFile()
        self.addCleanup(wsgi.close)
        os.utime(wsgi.name, (0, 0))
        self.wsgi = wsgi.name
        self.client = Client(enforce_csrf_checks=True)
        override = override_settings(DEPLOY_TOKEN='right', DEPLOY_WSGI_FILE=self.wsgi)
        override.enable()
        self.addCleanup(override.disable)
        patcher = patch('moviesstore.deploy.subprocess.run')
        self.run_step = patcher.start()
        self.addCleanup(patcher.stop)

    def deploy(self, token='right'):
        return self.client.post('/deploy/', headers={'X-Deploy-Token': token})

    def reloaded(self):
        return os.path.getmtime(self.wsgi) > 0

    def test_updates_then_reloads(self):
        self.assertEqual(self.deploy().status_code, 200)
        commands = [' '.join(call.args[0]) for call in self.run_step.call_args_list]
        for command, expected in zip(commands, ('git pull', 'pip install', 'migrate'), strict=True):
            self.assertIn(expected, command)
        # Downloading packages would freeze the live site.
        self.assertIn('--no-index', commands[1])
        self.assertTrue(self.reloaded())

    def test_refuses_everyone_else(self):
        self.assertEqual(self.deploy('wrong').status_code, 404)
        self.assertEqual(self.client.post('/deploy/').status_code, 404)
        self.assertEqual(self.client.get('/deploy/').status_code, 405)
        with override_settings(DEPLOY_TOKEN=''):
            self.assertEqual(self.deploy('').status_code, 404)
        self.run_step.assert_not_called()

    def test_a_failed_step_stops_without_reloading_or_leaking_details(self):
        self.run_step.side_effect = subprocess.CalledProcessError(1, 'git', output='private')
        with self.assertLogs('moviesstore.deploy', 'ERROR') as logs:
            response = self.deploy()
        self.assertContains(response, 'Could not get the new code', status_code=500)
        self.assertNotContains(response, 'private', status_code=500)
        self.assertIn('private', logs.output[0])
        self.assertEqual(self.run_step.call_count, 1)
        self.assertFalse(self.reloaded())
