"""
WSGI config for config project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.1/howto/deployment/wsgi/
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

application = get_wsgi_application()

# Telegram bot webhook'ini o'rnatish (faqat server ishga tushganda; manage.py buyruqlarida emas)
from config.telegram import start_webhook_registration  # noqa: E402

start_webhook_registration()
