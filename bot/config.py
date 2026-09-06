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
