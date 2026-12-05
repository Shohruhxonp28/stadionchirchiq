"""Telegram Bot API'ga oddiy (sinxron) murojaat."""
import logging

import requests
from django.conf import settings

logger = logging.getLogger(__name__)


def call(method: str, **params):
    """Bot API metodini chaqiradi. Muvaffaqiyatli bo'lsa `result`, aks holda None qaytaradi."""
    if not settings.BOT_TOKEN:
        logger.warning('BOT_TOKEN yo\'q — Telegram %s chaqirilmadi', method)
        return None
    try:
        response = requests.post(
            f'https://api.telegram.org/bot{settings.BOT_TOKEN}/{method}',
            json={k: v for k, v in params.items() if v is not None},
            timeout=10,
        )
        payload = response.json()
    except (requests.RequestException, ValueError):
        logger.exception('Telegram %s so\'rovi bajarilmadi', method)
        return None
    if not payload.get('ok'):
        logger.warning('Telegram %s xatosi: %s', method, payload.get('description'))
        return None
    return payload.get('result')


def send_message(chat_id: int, text: str, reply_markup: dict | None = None):
    return call(
        'sendMessage', chat_id=chat_id, text=text, parse_mode='HTML',
        reply_markup=reply_markup, link_preview_options={'is_disabled': True},
    )


def edit_message(chat_id: int, message_id: int, text: str, reply_markup: dict | None = None):
    return call(
        'editMessageText', chat_id=chat_id, message_id=message_id, text=text, parse_mode='HTML',
        reply_markup=reply_markup or {'inline_keyboard': []}, link_preview_options={'is_disabled': True},
    )


def answer_callback(callback_id: str, text: str = '', show_alert: bool = False):
    return call('answerCallbackQuery', callback_query_id=callback_id, text=text or None, show_alert=show_alert)


_bot_username: str | None = None


def bot_username() -> str | None:
    """Botning @username'i (getMe orqali bir marta olinadi)."""
    global _bot_username
    if settings.BOT_USERNAME:
        return settings.BOT_USERNAME.lstrip('@')
    if _bot_username is None:
        me = call('getMe')
        if isinstance(me, dict) and me.get('username'):
            _bot_username = me['username']
    return _bot_username


def webapp_button(text: str, path: str = '') -> dict | None:
    """Mini App'ni ochadigan tugma (faqat HTTPS manzil bo'lsa)."""
    url = settings.WEBAPP_URL
    if not url.startswith('https://'):
        return None
    return {'text': text, 'web_app': {'url': url.rstrip('/') + '/' + path.lstrip('/') if path else url}}
