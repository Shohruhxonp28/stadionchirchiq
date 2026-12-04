"""
Botni alohida servis sifatida ishga tushirish (ixtiyoriy).

Odatda bot Django backend ichida ishlaydi (backend/config/telegram.py) — alohida
servis kerak emas. Bu fayl alohida ishga tushirish uchun:
- webhook: WEBHOOK_BASE_URL (yoki RENDER_EXTERNAL_URL) bo'lsa, aiohttp server $PORT da;
- polling: aks holda.
Diqqat: bot bir vaqtda faqat bitta joyda ishlay oladi.
"""
import asyncio
import logging
import os
import sys
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from aiohttp import web
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

from bot.config import ADMIN_TELEGRAM_IDS, WEBAPP_URL
from bot.core import (
    BOT_COMMANDS,
    create_bot,
    get_dispatcher,
    is_token_valid,
    register_webhook,
    webhook_secret,
)
from bot.keyboards.start import is_webapp_url_valid

logging.basicConfig(level=logging.INFO, stream=sys.stdout)
logger = logging.getLogger(__name__)

WEBHOOK_PATH = '/telegram/webhook'
WEBHOOK_BASE_URL = (os.getenv('WEBHOOK_BASE_URL') or os.getenv('RENDER_EXTERNAL_URL') or '').rstrip('/')


def check_config() -> None:
    if not is_token_valid():
        logger.error(
            "BOT_TOKEN sozlanmagan yoki noto'g'ri. "
            "@BotFather'dan olingan haqiqiy tokenni .env ga (Render'da Environment'ga) yozing."
        )
        sys.exit(1)
    if not is_webapp_url_valid():
        logger.warning("WEBAPP_URL=%s HTTPS emas: Telegram Mini App tugmasi ko'rsatilmaydi.", WEBAPP_URL)
    if not ADMIN_TELEGRAM_IDS:
        logger.warning("ADMIN_TELEGRAM_IDS bo'sh: hech kim admin sifatida tanilmaydi. ID'ni /myid orqali bilib oling.")
    else:
        logger.info("Adminlar soni: %d", len(ADMIN_TELEGRAM_IDS))


async def health(_request: web.Request) -> web.Response:
    return web.json_response({'status': 'ok', 'service': 'stadion-chirchiq-bot'})


def build_webhook_app() -> web.Application:
    bot, dp = create_bot(), get_dispatcher()

    async def on_startup() -> None:
        await register_webhook(f'{WEBHOOK_BASE_URL}{WEBHOOK_PATH}')

    dp.startup.register(on_startup)

    app = web.Application()
    app.router.add_get('/', health)
    app.router.add_get('/health', health)
    SimpleRequestHandler(dispatcher=dp, bot=bot, secret_token=webhook_secret()).register(app, path=WEBHOOK_PATH)
    setup_application(app, dp, bot=bot)
    return app


async def run_polling() -> None:
    bot, dp = create_bot(), get_dispatcher()
    try:
        await bot.set_my_commands(BOT_COMMANDS)
        # Diqqat: bu Render'dagi webhook'ni o'chiradi
        await bot.delete_webhook(drop_pending_updates=True)
        logger.info("Polling rejimi: bot ishga tushdi")
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


def main() -> None:
    check_config()
    if WEBHOOK_BASE_URL:
        port = int(os.getenv('PORT', '8080'))
        logger.info("Webhook rejimi: 0.0.0.0:%d", port)
        web.run_app(build_webhook_app(), host='0.0.0.0', port=port)
    else:
        asyncio.run(run_polling())


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        logger.info("Bot stopped.")
