import logging
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables
env_file = BASE_DIR / '.env'
if env_file.exists():
    load_dotenv(env_file)

BOT_TOKEN = os.getenv('BOT_TOKEN', '')
WEBAPP_URL = os.getenv('WEBAPP_URL', 'http://localhost:5173')
BACKEND_API_URL = os.getenv('BACKEND_API_URL', 'http://127.0.0.1:8000/api')
DEFAULT_CITY = os.getenv('DEFAULT_CITY_SLUG', 'chirchiq')


def _parse_admin_ids(raw: str) -> frozenset[int]:
    """'123, 456' -> {123, 456}. Noto'g'ri qiymatlar logga yoziladi va tashlab yuboriladi."""
    ids = set()
    for part in raw.split(','):
        part = part.strip()
        if not part:
            continue
        if part.lstrip('-').isdigit():
            ids.add(int(part))
        else:
            logging.getLogger(__name__).warning("ADMIN_TELEGRAM_IDS: noto'g'ri ID e'tiborsiz qoldirildi: %r", part)
    return frozenset(ids)


# Platforma adminlari (Telegram user ID'lari, vergul bilan)
ADMIN_TELEGRAM_IDS = _parse_admin_ids(os.getenv('ADMIN_TELEGRAM_IDS', ''))


def is_admin(user_id: int | None) -> bool:
    return user_id is not None and user_id in ADMIN_TELEGRAM_IDS
