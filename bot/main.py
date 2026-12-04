import asyncio
import logging
import re
import sys
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.types import BotCommand

from bot.config import ADMIN_TELEGRAM_IDS, BOT_TOKEN, WEBAPP_URL
from bot.handlers.start import router as start_router
from bot.keyboards.start import is_webapp_url_valid

logging.basicConfig(level=logging.INFO, stream=sys.stdout)
logger = logging.getLogger(__name__)

# Telegram token formati: <raqamli bot id>:<35 belgili kalit>
TOKEN_PATTERN = re.compile(r'^\d{5,}:[A-Za-z0-9_-]{30,}$')
PLACEHOLDER_TOKENS = {
    'your_telegram_bot_token_here',
    '7123456789:ABCdefGHIjklMNOpqrsTUVwxyz123456789',  # eski .env.example namunasi
}


async def main():
    if not BOT_TOKEN or BOT_TOKEN in PLACEHOLDER_TOKENS or not TOKEN_PATTERN.match(BOT_TOKEN):
        logger.error(
            "BOT_TOKEN .env faylida sozlanmagan yoki noto'g'ri. "
            "@BotFather'dan olingan haqiqiy tokenni .env ga yozing."
        )
        sys.exit(1)

    if not is_webapp_url_valid():
        logger.warning(
            "WEBAPP_URL=%s HTTPS emas: Telegram Mini App tugmasi ko'rsatilmaydi. "
            "Lokal sinov uchun ngrok kabi HTTPS tunneldan foydalaning.",
            WEBAPP_URL,
        )

    if not ADMIN_TELEGRAM_IDS:
        logger.warning("ADMIN_TELEGRAM_IDS bo'sh: hech kim admin sifatida tanilmaydi. ID'ni /myid orqali bilib oling.")
    else:
        logger.info("Adminlar soni: %d", len(ADMIN_TELEGRAM_IDS))

    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    dp = Dispatcher()
    dp.include_router(start_router)

    try:
        await bot.set_my_commands([
            BotCommand(command='start', description="Botni ishga tushirish / Запуск"),
            BotCommand(command='help', description="Yordam / Помощь"),
            BotCommand(command='myid', description="Telegram ID'm / Мой ID"),
        ])
        logger.info("Bot starting up...")
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot stopped.")
