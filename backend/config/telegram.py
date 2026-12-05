"""
Telegram webhook: Telegram update'larini qabul qilib, core.bot ga uzatadi.
Server (gunicorn) ishga tushganda webhook manzili avtomatik o'rnatiladi.
"""
import hashlib
import hmac
import json
import logging
import os
import threading

from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

logger = logging.getLogger(__name__)

WEBHOOK_PATH = 'telegram/webhook/'


def webhook_secret() -> str:
    """Telegram so'rovlarini soxtalaridan ajratish uchun (berilmasa tokendan hosil qilinadi)."""
    return os.getenv('WEBHOOK_SECRET') or hashlib.sha256(settings.BOT_TOKEN.encode()).hexdigest()


@csrf_exempt
@require_POST
def telegram_webhook(request):
    if not settings.BOT_TOKEN:
        return HttpResponse('Bot sozlanmagan', status=503)
    received = request.headers.get('X-Telegram-Bot-Api-Secret-Token', '')
    if not hmac.compare_digest(received, webhook_secret()):
        return HttpResponse('Forbidden', status=403)
    try:
        update = json.loads(request.body)
    except ValueError:
        return HttpResponse('Bad JSON', status=400)

    from core.bot import handle_update
    try:
        handle_update(update)
    except Exception:
        # 200 qaytaramiz — aks holda Telegram shu update'ni qayta-qayta yuboradi
        logger.exception("Telegram update'ni qayta ishlashda xato")
    return JsonResponse({'ok': True})


def get_webhook_url() -> str | None:
    base = settings.PUBLIC_URL
    return f'{base}/{WEBHOOK_PATH}' if base.startswith('https://') else None


def start_webhook_registration() -> threading.Thread | None:
    """Webhook'ni fon oqimida o'rnatadi, server ishga tushishini sekinlashtirmaydi."""
    if not settings.BOT_TOKEN:
        logger.warning("BOT_TOKEN berilmagan — Telegram bot o'chiq.")
        return None
    url = get_webhook_url()
    if not url:
        logger.info('HTTPS manzil yo\'q (RENDER_EXTERNAL_URL/PUBLIC_URL) — webhook o\'rnatilmadi.')
        return None

    def _run():
        from core.bot import register_webhook
        try:
            register_webhook(url, webhook_secret())
        except Exception:
            logger.exception("Telegram webhook'ni o'rnatib bo'lmadi")

    thread = threading.Thread(target=_run, name='telegram-webhook-setup', daemon=True)
    thread.start()
    return thread
