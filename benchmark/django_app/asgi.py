"""ASGI application for Django benchmark."""

import os
import sys
from pathlib import Path

# Add parent directory to path to import dj-msgspec
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

# Django setup
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'benchmark.django_app.settings')

from django.conf import settings
if not settings.configured:
    settings.configure(
        DEBUG=False,
        SECRET_KEY='benchmark-secret-key',
        ALLOWED_HOSTS=['*'],
        INSTALLED_APPS=[
            'django.contrib.contenttypes',
            'django.contrib.auth',
        ],
        MIDDLEWARE=[],
        ROOT_URLCONF='benchmark.urls',
        DATABASES={
            'default': {
                'ENGINE': 'django.db.backends.sqlite3',
                'NAME': ':memory:',
            }
        },
        USE_TZ=True,
    )

import django
django.setup()

# Import the application after Django is configured
from django.core.asgi import get_asgi_application
application = get_asgi_application()
