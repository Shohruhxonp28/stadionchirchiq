"""
Telegram botni Django backend ichida ishlatish (webhook).

- POST /telegram/webhook/ — Telegram update'larini qabul qiladi va bot handlerlariga uzatadi.
- start_webhook_registration() — gunicorn ishga tushganda (wsgi.py) webhook manzilini
  Telegram'ga o'rnatadi. Render'da manzil RENDER_EXTERNAL_URL dan olinadi.
"""
import asyncio
import hmac
import json
import logging
import os
import sys
import threading
from pathlib import Path

from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

# bot/ paketi repo ildizida joylashgan: backend/config/telegram.py -> repo ildizi
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.append(str(PROJECT_ROOT))

from bot.core import is_token_valid, process_update, register_webhook, webhook_secret  # noqa: E402

logger = logging.getLogger(__name__)

WEBHOOK_PATH = 'telegram/webhook/'


@csrf_exempt
@require_POST
def telegram_webhook(request):
    if not is_token_valid():
        return HttpResponse('Bot sozlanmagan', status=503)

    received = request.headers.get('X-Telegram-Bot-Api-Secret-Token', '')
    if not hmac.compare_digest(received, webhook_secret()):
        return HttpResponse('Forbidden', status=403)

    try:
        data = json.loads(request.body)
    except ValueError:
        return HttpResponse('Bad JSON', status=400)

    try:
        asyncio.run(process_update(data))
    except Exception:
        # 200 qaytaramiz — aks holda Telegram shu update'ni qayta-qayta yuboradi
        logger.exception("Telegram update'ni qayta ishlashda xato")
    return JsonResponse({'ok': True})


def get_webhook_url() -> str | None:
    base = (os.getenv('WEBHOOK_BASE_URL') or os.getenv('RENDER_EXTERNAL_URL') or '').rstrip('/')
    return f'{base}/{WEBHOOK_PATH}' if base.startswith('https://') else None


def start_webhook_registration() -> threading.Thread | None:
    """Webhook'ni fon oqimida o'rnatadi, server ishga tushishini sekinlashtirmaydi."""
    if not is_token_valid():
        logger.warning("BOT_TOKEN berilmagan yoki noto'g'ri — Telegram bot o'chiq.")
        return None
    url = get_webhook_url()
    if not url:
        logger.info("HTTPS manzil yo'q (RENDER_EXTERNAL_URL/WEBHOOK_BASE_URL) — webhook o'rnatilmadi.")
        return None

    def _run():
        try:
            asyncio.run(register_webhook(url))
        except Exception:
            logger.exception("Telegram webhook'ni o'rnatib bo'lmadi")

    thread = threading.Thread(target=_run, name='telegram-webhook-setup', daemon=True)
    thread.start()
    return thread
