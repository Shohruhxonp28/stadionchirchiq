"""
Botning umumiy qismi: bot obyektini yaratish, dispatcher, webhook va update'larni qayta ishlash.
Ham alohida bot servisi (bot/main.py), ham Django backend (config/telegram.py) foydalanadi.
"""
import hashlib
import logging
import re

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand, Update

from bot.config import BOT_TOKEN, WEBHOOK_SECRET_ENV
from bot.handlers.start import router as start_router

logger = logging.getLogger(__name__)

# Telegram token formati: <raqamli bot id>:<kalit>
TOKEN_PATTERN = re.compile(r'^\d{5,}:[A-Za-z0-9_-]{30,}$')
PLACEHOLDER_TOKENS = {
    'your_telegram_bot_token_here',
    '7123456789:ABCdefGHIjklMNOpqrsTUVwxyz123456789',  # eski .env.example namunasi
}

BOT_COMMANDS = [
    BotCommand(command='start', description="Botni ishga tushirish / Запуск"),
    BotCommand(command='help', description="Yordam / Помощь"),
    BotCommand(command='myid', description="Telegram ID'm / Мой ID"),
]


def is_token_valid(token: str = BOT_TOKEN) -> bool:
    return bool(token) and token not in PLACEHOLDER_TOKENS and bool(TOKEN_PATTERN.match(token))


def webhook_secret() -> str:
    """Telegram so'rovlarini soxtalaridan ajratish uchun maxfiy kalit (berilmasa tokendan hosil qilinadi)."""
    return WEBHOOK_SECRET_ENV or hashlib.sha256(BOT_TOKEN.encode()).hexdigest()


def create_bot() -> Bot:
    return Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))


_dispatcher: Dispatcher | None = None


def get_dispatcher() -> Dispatcher:
    """Router faqat bitta dispatcher'ga ulanishi mumkin, shuning uchun bitta nusxa saqlanadi."""
    global _dispatcher
    if _dispatcher is None:
        _dispatcher = Dispatcher()
        _dispatcher.include_router(start_router)
    return _dispatcher


async def process_update(data: dict) -> None:
    """Bitta Telegram update'ni qayta ishlaydi (webhook orqali kelgan JSON)."""
    bot = create_bot()
    try:
        update = Update.model_validate(data, context={'bot': bot})
        await get_dispatcher().feed_update(bot, update)
    finally:
        await bot.session.close()


async def register_webhook(url: str) -> None:
    """Telegram'ga webhook manzilini va bot buyruqlarini o'rnatadi."""
    bot = create_bot()
    try:
        await bot.set_my_commands(BOT_COMMANDS)
        await bot.set_webhook(
            url,
            secret_token=webhook_secret(),
            allowed_updates=get_dispatcher().resolve_used_update_types(),
        )
        logger.info("Telegram webhook o'rnatildi: %s", url)
    finally:
        await bot.session.close()
