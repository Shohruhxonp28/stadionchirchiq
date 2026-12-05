"""Server ishga tushganda bajariladigan ishlar.

Render'ning bepul tarifida alohida "pre-deploy" buyrug'i yo'q, shuning uchun
migratsiyalar va static fayllar shu yerda avtomatik tayyorlanadi.
AUTO_MIGRATE=False qilib o'chirib qo'yish mumkin.
"""
import logging
import os

from django.conf import settings
from django.core.management import call_command

logger = logging.getLogger(__name__)


def run_startup_tasks() -> None:
    if os.getenv('AUTO_MIGRATE', 'True').lower() not in ('1', 'true', 'yes', 'on'):
        return
    try:
        call_command('migrate', interactive=False, verbosity=0)
    except Exception:  # noqa: BLE001 — server baribir ishga tushsin, xato logda ko'rinadi
        logger.exception('Avtomatik migratsiya bajarilmadi')
    if not settings.DEBUG and not (settings.STATIC_ROOT / 'staticfiles.json').exists():
        try:
            call_command('collectstatic', interactive=False, verbosity=0)
        except Exception:  # noqa: BLE001
            logger.exception('collectstatic bajarilmadi')
