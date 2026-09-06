from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo
from bot.config import WEBAPP_URL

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

    buttons = [
        [
            InlineKeyboardButton(
                text=btn_text,
                web_app=WebAppInfo(url=WEBAPP_URL)
            )
        ],
        [
            InlineKeyboardButton(
                text="🌐 Tilni o'zgartirish / Сменить язык",
                callback_data="change_language"
            )
        ]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)
