import logging

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo

from bot.config import WEBAPP_URL

logger = logging.getLogger(__name__)

SUPPORTED_LANGUAGES = ('uz', 'ru')


def is_webapp_url_valid(url: str = WEBAPP_URL) -> bool:
    """Telegram WebApp tugmalari faqat HTTPS manzillarni qabul qiladi."""
    return url.lower().startswith('https://')


def get_language_keyboard() -> InlineKeyboardMarkup:
    """Keyboard for first-time language selection"""
    buttons = [
        [
            InlineKeyboardButton(text="🇺🇿 O'zbekcha", callback_data="lang_uz"),
            InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang_ru"),
        ]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_main_menu_keyboard(lang: str = 'uz', role: str = 'CUSTOMER') -> InlineKeyboardMarkup:
    """Main menu keyboard with WebApp button"""
    if lang == 'ru':
        btn_text = "🏟 Открыть Мини Апп" if role == 'CUSTOMER' else "🏟 Панель Управления"
    else:
        btn_text = "🏟 Mini Appni Ochish" if role == 'CUSTOMER' else "🏟 Boshqaruv Paneli"

    buttons = []
    if is_webapp_url_valid():
        buttons.append([InlineKeyboardButton(text=btn_text, web_app=WebAppInfo(url=WEBAPP_URL))])
    else:
        # HTTP manzil bilan Telegram xabarni rad etadi (BUTTON_URL_INVALID),
        # shuning uchun tugmani qo'shmaymiz va ogohlantiramiz.
        logger.warning(
            "WEBAPP_URL (%s) HTTPS emas — Mini App tugmasi ko'rsatilmaydi. "
            "Telegram faqat https:// manzillarni qabul qiladi (masalan, ngrok tunnel).",
            WEBAPP_URL,
        )

    buttons.append([
        InlineKeyboardButton(
            text="🌐 Tilni o'zgartirish / Сменить язык",
            callback_data="change_language"
        )
    ])
    return InlineKeyboardMarkup(inline_keyboard=buttons)
