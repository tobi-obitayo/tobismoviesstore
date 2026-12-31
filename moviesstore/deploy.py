"""Lets GitHub tell the live site to update itself after a push.

.github/workflows/deploy.yml calls this once the tests pass. It only ever runs
the fixed steps below, and only for a caller who knows DEPLOY_TOKEN.
"""
import logging
import os
import subprocess
import sys
from pathlib import Path

from django.conf import settings
from django.http import Http404, HttpResponse
from django.utils.crypto import constant_time_compare
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

logger = logging.getLogger(__name__)

# Not sys.executable: inside a web app that can be the web server instead.
PYTHON = str(Path(sys.prefix) / 'bin' / f'python{sys.version_info.major}.{sys.version_info.minor}')

STEPS = [
    ('get the new code', ['git', 'pull', '--ff-only', 'origin', 'main']),
    # --no-index: only check, never download. The site can't answer visitors while
    # this runs, and a half-finished install could break it.
    ('find every package in requirements.txt', [PYTHON, '-m', 'pip', 'install',
        '--no-index', '--disable-pip-version-check', '-q', '-r', 'requirements.txt']),
    ('update the database', [PYTHON, 'manage.py', 'migrate', '--noinput']),
]


# GitHub has no login or CSRF cookie here. The token is what proves it's allowed.
@csrf_exempt
@require_POST
def deploy(request):
    token = request.headers.get('X-Deploy-Token', '')
    if not settings.DEPLOY_TOKEN or not constant_time_compare(token, settings.DEPLOY_TOKEN):
        raise Http404
    for name, command in STEPS:
        try:
            subprocess.run(command, cwd=settings.BASE_DIR, check=True, timeout=120,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        except (OSError, subprocess.SubprocessError) as error:
            # GitHub's log is public, so the details stay in the server's error log.
            logger.error('Deploy failed: %s\n%s\n%s', name, error, getattr(error, 'output', ''))
            return HttpResponse(f'Could not {name}. See the error log on PythonAnywhere.\n',
                status=500, content_type='text/plain')
    # PythonAnywhere reloads the site when this file's modified time changes.
    # Last, so the old version keeps running if a step above fails.
    try:
        os.utime(settings.DEPLOY_WSGI_FILE)
    except OSError as error:
        logger.error('Deploy failed: reload\n%s', error)
        return HttpResponse('Updated, but could not reload the site.\n',
            status=500, content_type='text/plain')
    return HttpResponse('Updated.\n', content_type='text/plain')
