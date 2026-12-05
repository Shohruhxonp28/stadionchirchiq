"""
Telegram bot (webhook orqali Django ichida ishlaydi).

- /start — salomlashish va Mini App tugmasi
- /help, /myid
- Stadion egasi uchun bron so'rovini tasdiqlash/rad etish tugmalari (bk:ok|no|cancel:<id>)
"""
import logging
from html import escape

from django.conf import settings

from . import telegram_api as tg
from .auth import upsert_user
from .models import Booking, Stadium
from .services import BookingError, can_manage, change_status

logger = logging.getLogger(__name__)

TEXTS = {
    'uz': {
        'start': (
            "Assalomu alaykum, {name}! ⚽\n\n"
            "<b>Stadion Chirchiq</b> — futbol maydonlarini onlayn bron qilish xizmati.\n\n"
            "• Maydonlar, narxlar va ish vaqtlari\n"
            "• Bo'sh va band vaqtlarni ko'rish\n"
            "• Bir necha soniyada bron qilish\n\n"
            "Boshlash uchun pastdagi tugmani bosing 👇"
        ),
        'open': '⚽ Maydonlarni ko\'rish',
        'no_webapp': "⚠️ Ilova hozircha sozlanmagan. Birozdan so'ng urinib ko'ring.",
        'help': (
            "ℹ️ <b>Yordam</b>\n\n"
            "1. «Maydonlarni ko'rish» tugmasini bosing\n"
            "2. Stadionni tanlang va «Band qilish»ni bosing\n"
            "3. Sana va bo'sh vaqtni belgilang\n"
            "4. Stadion egasi tasdiqlagach, shu yerda xabar olasiz\n\n"
            "/start — bosh menyu\n/myid — Telegram ID'ingiz"
        ),
        'owner_hint': "\n\n🏟 Siz stadion egasisiz: bron so'rovlari shu chatga keladi.",
        'admin_hint': '\n\n🛡 Siz adminsiz: Mini App → Profil → Admin panel.',
    },
    'ru': {
        'start': (
            "Здравствуйте, {name}! ⚽\n\n"
            "<b>Stadion Chirchiq</b> — онлайн-бронирование футбольных полей.\n\n"
            "• Поля, цены и часы работы\n"
            "• Свободное и занятое время\n"
            "• Бронирование за несколько секунд\n\n"
            "Нажмите кнопку ниже, чтобы начать 👇"
        ),
        'open': '⚽ Смотреть поля',
        'no_webapp': '⚠️ Приложение пока не настроено. Попробуйте позже.',
        'help': (
            "ℹ️ <b>Помощь</b>\n\n"
            "1. Нажмите «Смотреть поля»\n"
            "2. Выберите стадион и нажмите «Забронировать»\n"
            "3. Выберите дату и свободное время\n"
            "4. После подтверждения владельцем вы получите сообщение здесь\n\n"
            "/start — главное меню\n/myid — ваш Telegram ID"
        ),
        'owner_hint': '\n\n🏟 Вы владелец стадиона: заявки приходят в этот чат.',
        'admin_hint': '\n\n🛡 Вы администратор: Mini App → Профиль → Админ-панель.',
    },
}

ACTIONS = {
    'ok': Booking.Status.CONFIRMED,
    'no': Booking.Status.REJECTED,
    'cancel': Booking.Status.CANCELLED,
}
ACTION_DONE = {
    Booking.Status.CONFIRMED: '✅ Tasdiqlandi, mijozga xabar yuborildi',
    Booking.Status.REJECTED: '❌ Rad etildi, mijozga xabar yuborildi',
    Booking.Status.CANCELLED: '🚫 Bekor qilindi, mijozga xabar yuborildi',
}


def handle_update(update: dict) -> None:
    if 'message' in update:
        handle_message(update['message'])
    elif 'callback_query' in update:
        handle_callback(update['callback_query'])


def _lang(user) -> str:
    return user.language if user.language in TEXTS else 'uz'


def _open_keyboard(t: dict) -> dict | None:
    button = tg.webapp_button(t['open'])
    return {'inline_keyboard': [[button]]} if button else None


def handle_message(message: dict) -> None:
    chat = message.get('chat') or {}
    sender = message.get('from')
    if chat.get('type') != 'private' or not sender or sender.get('is_bot'):
        return
    user = upsert_user(sender)
    t = TEXTS[_lang(user)]
    text = (message.get('text') or '').strip()
    command = text.split()[0].split('@')[0].lower() if text.startswith('/') else ''

    if command == '/help':
        tg.send_message(chat['id'], t['help'], _open_keyboard(t))
    elif command == '/myid':
        role_lines = []
        if user.is_admin:
            role_lines.append('🛡 Admin')
        owned = list(Stadium.objects.filter(owner_telegram_id=user.telegram_id).values_list('name', flat=True))
        if owned:
            role_lines.append('🏟 ' + ', '.join(escape(n) for n in owned))
        tg.send_message(
            chat['id'],
            f'🆔 Telegram ID: <code>{user.telegram_id}</code>' + ('\n' + '\n'.join(role_lines) if role_lines else ''),
        )
    else:
        # /start va boshqa har qanday xabar — bosh menyu
        reply = t['start'].format(name=escape(user.first_name or 'do\'stim'))
        if Stadium.objects.filter(owner_telegram_id=user.telegram_id).exists():
            reply += t['owner_hint']
        if user.is_admin:
            reply += t['admin_hint']
        keyboard = _open_keyboard(t)
        if keyboard is None:
            reply += '\n\n' + t['no_webapp']
        tg.send_message(chat['id'], reply, keyboard)


def handle_callback(callback: dict) -> None:
    data = callback.get('data') or ''
    callback_id = callback['id']
    parts = data.split(':')
    if len(parts) != 3 or parts[0] != 'bk' or parts[1] not in ACTIONS or not parts[2].isdigit():
        tg.answer_callback(callback_id)
        return

    booking = Booking.objects.select_related('stadium').filter(pk=int(parts[2])).first()
    if booking is None:
        tg.answer_callback(callback_id, 'Bron topilmadi', show_alert=True)
        return
    if not can_manage(callback['from']['id'], booking):
        tg.answer_callback(callback_id, "Bu bronni boshqarishga ruxsatingiz yo'q", show_alert=True)
        return

    new_status = ACTIONS[parts[1]]
    try:
        change_status(booking.pk, new_status, by='owner')
    except BookingError as error:
        tg.answer_callback(callback_id, error.message, show_alert=True)
        return
    tg.answer_callback(callback_id, ACTION_DONE[new_status])


def register_webhook(webhook_url: str, secret: str) -> None:
    """Webhook, buyruqlar va chat menyusidagi Mini App tugmasini o'rnatadi."""
    tg.call('setMyCommands', commands=[
        {'command': 'start', 'description': 'Bosh menyu / Главное меню'},
        {'command': 'help', 'description': 'Yordam / Помощь'},
        {'command': 'myid', 'description': "Telegram ID'm / Мой ID"},
    ])
    if settings.WEBAPP_URL.startswith('https://'):
        tg.call('setChatMenuButton', menu_button={
            'type': 'web_app', 'text': 'Ochish', 'web_app': {'url': settings.WEBAPP_URL},
        })
    result = tg.call(
        'setWebhook', url=webhook_url, secret_token=secret,
        allowed_updates=['message', 'callback_query'],
    )
    if result:
        logger.info("Telegram webhook o'rnatildi: %s", webhook_url)
