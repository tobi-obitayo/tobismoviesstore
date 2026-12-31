# Settings that are different on each computer.
#
# 1. Copy this file to moviesstore/local_settings.py
# 2. Make a new key with this command, and paste it in below:
#    python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"
# 3. On your own computer, set DEBUG to True. On the live site, keep it False.
#
# Never commit local_settings.py.

SECRET_KEY = 'paste-your-new-key-here'
DEBUG = False

# Only on the live site, for automatic updates. See HOW_IT_WORKS.md.
# DEPLOY_TOKEN = 'paste-your-deploy-token-here'
