"""
Bot ishga tushirish nuqtasi.

Ikki rejim:
- webhook: WEBHOOK_BASE_URL (yoki Render avtomatik beradigan RENDER_EXTERNAL_URL)
  berilgan bo'lsa. Bot aiohttp server sifatida $PORT da ishlaydi — Render'ning
  bepul Web Service'i uchun.
- polling: aks holda (lokal ishlash uchun).
"""
import asyncio
import hashlib
import logging
import os
import re
import sys
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.types import BotCommand
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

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

WEBHOOK_PATH = '/telegram/webhook'
WEBHOOK_BASE_URL = (os.getenv('WEBHOOK_BASE_URL') or os.getenv('RENDER_EXTERNAL_URL') or '').rstrip('/')
# Telegram so'rovlarini soxtalaridan ajratish uchun maxfiy kalit (berilmasa tokendan hosil qilinadi)
WEBHOOK_SECRET = os.getenv('WEBHOOK_SECRET') or hashlib.sha256(BOT_TOKEN.encode()).hexdigest()

BOT_COMMANDS = [
    BotCommand(command='start', description="Botni ishga tushirish / Запуск"),
    BotCommand(command='help', description="Yordam / Помощь"),
    BotCommand(command='myid', description="Telegram ID'm / Мой ID"),
]


def check_config() -> None:
    if not BOT_TOKEN or BOT_TOKEN in PLACEHOLDER_TOKENS or not TOKEN_PATTERN.match(BOT_TOKEN):
        logger.error(
            "BOT_TOKEN sozlanmagan yoki noto'g'ri. "
            "@BotFather'dan olingan haqiqiy tokenni .env ga (Render'da Environment'ga) yozing."
        )
        sys.exit(1)

    if not is_webapp_url_valid():
        logger.warning(
            "WEBAPP_URL=%s HTTPS emas: Telegram Mini App tugmasi ko'rsatilmaydi.",
            WEBAPP_URL,
        )

    if not ADMIN_TELEGRAM_IDS:
        logger.warning("ADMIN_TELEGRAM_IDS bo'sh: hech kim admin sifatida tanilmaydi. ID'ni /myid orqali bilib oling.")
    else:
        logger.info("Adminlar soni: %d", len(ADMIN_TELEGRAM_IDS))


def create_bot() -> Bot:
    return Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))


def create_dispatcher() -> Dispatcher:
    dp = Dispatcher()
    dp.include_router(start_router)
    return dp


# ---------------------------------------------------------------- webhook rejimi

async def health(_request: web.Request) -> web.Response:
    """Render health check va uyg'otish uchun."""
    return web.json_response({'status': 'ok', 'service': 'stadion-chirchiq-bot'})


def build_webhook_app(bot: Bot, dp: Dispatcher) -> web.Application:
    async def on_startup(bot: Bot) -> None:
        await bot.set_my_commands(BOT_COMMANDS)
        await bot.set_webhook(
            f'{WEBHOOK_BASE_URL}{WEBHOOK_PATH}',
            secret_token=WEBHOOK_SECRET,
            allowed_updates=dp.resolve_used_update_types(),
        )
        logger.info("Webhook o'rnatildi: %s%s", WEBHOOK_BASE_URL, WEBHOOK_PATH)

    dp.startup.register(on_startup)

    app = web.Application()
    app.router.add_get('/', health)
    app.router.add_get('/health', health)
    SimpleRequestHandler(dispatcher=dp, bot=bot, secret_token=WEBHOOK_SECRET).register(app, path=WEBHOOK_PATH)
    setup_application(app, dp, bot=bot)
    return app


def run_webhook() -> None:
    bot, dp = create_bot(), create_dispatcher()
    port = int(os.getenv('PORT', '8080'))
    logger.info("Webhook rejimi: 0.0.0.0:%d", port)
    web.run_app(build_webhook_app(bot, dp), host='0.0.0.0', port=port)


# ---------------------------------------------------------------- polling rejimi

async def run_polling() -> None:
    bot, dp = create_bot(), create_dispatcher()
    try:
        await bot.set_my_commands(BOT_COMMANDS)
        # Diqqat: bu Render'dagi webhook'ni o'chiradi — bot ikki joyda bir vaqtda ishlay olmaydi
        await bot.delete_webhook(drop_pending_updates=True)
        logger.info("Polling rejimi: bot ishga tushdi")
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


def main() -> None:
    check_config()
    if WEBHOOK_BASE_URL:
        run_webhook()
    else:
        asyncio.run(run_polling())


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        logger.info("Bot stopped.")
