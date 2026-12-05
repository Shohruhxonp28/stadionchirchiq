"""
Telegram Mini App autentifikatsiyasi.

Mini App har bir so'rovda `Authorization: tma <initData>` sarlavhasini yuboradi.
initData Telegram tomonidan bot tokeni bilan imzolangan — imzo tekshirilgach
foydalanuvchi bazada yaratiladi/yangilanadi.
https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app
"""
import hashlib
import hmac
import json
import time
from urllib.parse import parse_qsl

from django.conf import settings
from rest_framework import authentication, exceptions

from .models import TelegramUser


class InvalidInitData(Exception):
    pass


def validate_init_data(init_data: str, bot_token: str, max_age: int = 0) -> dict:
    """initData imzosini tekshiradi va Telegram foydalanuvchi ma'lumotini qaytaradi."""
    if not init_data or not bot_token:
        raise InvalidInitData('initData yoki bot token yo\'q')

    pairs = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = pairs.pop('hash', '')
    check_string = '\n'.join(f'{key}={pairs[key]}' for key in sorted(pairs))
    secret = hmac.new(b'WebAppData', bot_token.encode(), hashlib.sha256).digest()
    expected = hmac.new(secret, check_string.encode(), hashlib.sha256).hexdigest()
    if not received_hash or not hmac.compare_digest(expected, received_hash):
        raise InvalidInitData('imzo noto\'g\'ri')

    try:
        auth_date = int(pairs.get('auth_date', '0'))
    except ValueError:
        raise InvalidInitData('auth_date noto\'g\'ri')
    if max_age and time.time() - auth_date > max_age:
        raise InvalidInitData('initData eskirgan')

    try:
        user = json.loads(pairs.get('user', ''))
    except ValueError:
        raise InvalidInitData('user maydoni noto\'g\'ri')
    if not isinstance(user, dict) or not isinstance(user.get('id'), int):
        raise InvalidInitData('user.id yo\'q')
    return user


def upsert_user(data: dict) -> TelegramUser:
    """Telegram'dan kelgan ma'lumot bo'yicha foydalanuvchini yaratadi yoki yangilaydi."""
    fields = {
        'first_name': (data.get('first_name') or '')[:128],
        'last_name': (data.get('last_name') or '')[:128],
        'username': (data.get('username') or '')[:64],
    }
    user, created = TelegramUser.objects.get_or_create(
        telegram_id=data['id'],
        defaults={**fields, 'language': 'ru' if data.get('language_code') == 'ru' else 'uz'},
    )
    if not created:
        changed = [name for name, value in fields.items() if getattr(user, name) != value]
        if changed:
            for name in changed:
                setattr(user, name, fields[name])
            user.save(update_fields=[*changed, 'updated_at'])
    return user


class TelegramWebAppAuthentication(authentication.BaseAuthentication):
    def authenticate(self, request):
        header = request.headers.get('Authorization', '')
        if header[:4].lower() == 'tma ':
            try:
                data = validate_init_data(header[4:].strip(), settings.BOT_TOKEN, settings.TELEGRAM_INITDATA_MAX_AGE)
            except InvalidInitData:
                raise exceptions.AuthenticationFailed(
                    "Telegram ma'lumotlari tasdiqlanmadi. Ilovani bot orqali qayta oching."
                )
            return upsert_user(data), None

        # Faqat lokal ishlab chiqish uchun: brauzerda Telegram'siz sinash
        if settings.DEBUG:
            dev_id = request.headers.get('X-Dev-User-Id', '')
            if dev_id.isdigit():
                return upsert_user({'id': int(dev_id), 'first_name': 'Dev'}), None
        return None

    def authenticate_header(self, request):
        return 'tma'
