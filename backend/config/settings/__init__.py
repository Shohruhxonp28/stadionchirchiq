import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Build paths inside the project like this: BASE_DIR / 'subdir'.
# config/settings/__init__.py -> backend/
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Add apps directory to Python path
sys.path.insert(0, str(BASE_DIR / 'apps'))
sys.path.insert(0, str(BASE_DIR))

# Load environment variables from root .env or backend .env
root_env = BASE_DIR.parent / '.env'
if root_env.exists():
    load_dotenv(root_env)
else:
    load_dotenv(BASE_DIR / '.env')

from django.core.exceptions import ImproperlyConfigured


def env(name, default=''):
    """Env qiymatini oladi; `DJANGO_` prefiksli nomni ham qabul qiladi
    (masalan SECRET_KEY yoki DJANGO_SECRET_KEY)."""
    value = os.getenv(name)
    if value is None or value.strip() == '':
        value = os.getenv(f'DJANGO_{name}')
    if value is None or value.strip() == '':
        return default
    return value.strip()


def env_list(name, default=''):
    """Vergul bilan ajratilgan env qiymatini bo'sh joylarsiz ro'yxatga aylantiradi."""
    return [item.strip() for item in env(name, default).split(',') if item.strip()]


# DEBUG standart bo'yicha o'chiq — dev muhitda .env orqali yoqiladi
DEBUG = env('DEBUG', 'False').lower() in ('true', '1', 'yes')

INSECURE_DEV_SECRET_KEY = 'django-insecure-dev-only-key-do-not-use-in-production'
SECRET_KEY = env('SECRET_KEY')
if SECRET_KEY in ('', 'change-me') or SECRET_KEY.startswith('django-insecure'):
    if not DEBUG:
        raise ImproperlyConfigured(
            "Production rejimida (DEBUG=False) SECRET_KEY (yoki DJANGO_SECRET_KEY) "
            "muhit o'zgaruvchisi berilishi shart. Render'da: Environment -> "
            "SECRET_KEY -> Generate."
        )
    if SECRET_KEY in ('', 'change-me'):
        SECRET_KEY = INSECURE_DEV_SECRET_KEY

ALLOWED_HOSTS = env_list('ALLOWED_HOSTS', 'localhost,127.0.0.1' if not DEBUG else '*')
CSRF_TRUSTED_ORIGINS = env_list('CSRF_TRUSTED_ORIGINS')

# Render avtomatik beradigan domen (masalan, stadionchirchiq.onrender.com)
RENDER_EXTERNAL_HOSTNAME = os.getenv('RENDER_EXTERNAL_HOSTNAME')
if RENDER_EXTERNAL_HOSTNAME:
    if '*' not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)
    CSRF_TRUSTED_ORIGINS.append(f'https://{RENDER_EXTERNAL_HOSTNAME}')

# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # Third party packages
    'rest_framework',
    'corsheaders',

    # Loyiha ilovalari
    'core',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

# Database configuration: DB_ENGINE=postgresql va DB_NAME berilsa PostgreSQL,
# aks holda SQLite ishlatiladi. (Ulanish xatosida avtomatik SQLite'ga o'tilmaydi.)
DB_ENGINE = os.getenv('DB_ENGINE', 'django.db.backends.sqlite3')
if os.getenv('DATABASE_URL'):
    # Render/Heroku uslubidagi bitta URL (postgres://user:pass@host:port/name)
    import dj_database_url
    DATABASES = {'default': dj_database_url.config(conn_max_age=600, conn_health_checks=True)}
elif 'postgresql' in DB_ENGINE and os.getenv('DB_NAME'):
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': os.getenv('DB_NAME', 'statdionchirchiq'),
            'USER': os.getenv('DB_USER', 'postgres'),
            'PASSWORD': os.getenv('DB_PASSWORD', 'postgres'),
            'HOST': os.getenv('DB_HOST', 'localhost'),
            'PORT': os.getenv('DB_PORT', '5432'),
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Internationalization
LANGUAGE_CODE = 'uz'
TIME_ZONE = 'Asia/Tashkent'
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
# Production'da static fayllarni (admin CSS/JS) WhiteNoise beradi
STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {
        'BACKEND': (
            'django.contrib.staticfiles.storage.StaticFilesStorage'
            if DEBUG
            else 'whitenoise.storage.CompressedManifestStaticFilesStorage'
        ),
    },
}

# Media files (Stadium Photos, etc.)
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Django REST Framework
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'core.auth.TelegramWebAppAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.AllowAny',
    ],
    'DEFAULT_PARSER_CLASSES': [
        'rest_framework.parsers.JSONParser',
        'rest_framework.parsers.FormParser',
        'rest_framework.parsers.MultiPartParser',
    ],
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
        'rest_framework.renderers.BrowsableAPIRenderer',
    ],
}

# CORS Configuration
CORS_ALLOW_ALL_ORIGINS = DEBUG
CORS_ALLOWED_ORIGINS = env_list('CORS_ALLOWED_ORIGINS', 'http://localhost:5173,http://127.0.0.1:5173')
CORS_ALLOW_CREDENTIALS = True

# Production xavfsizlik sozlamalari (HTTPS proxy, masalan nginx, ortida)
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SECURE_SSL_REDIRECT = os.getenv('SECURE_SSL_REDIRECT', 'True').lower() in ('true', '1', 'yes')
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_HSTS_SECONDS = int(os.getenv('SECURE_HSTS_SECONDS', '0'))

# Celery & Redis
REDIS_URL = os.getenv('REDIS_URL', 'redis://127.0.0.1:6379/0')
CELERY_BROKER_URL = os.getenv('CELERY_BROKER_URL', REDIS_URL)
CELERY_RESULT_BACKEND = REDIS_URL
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = TIME_ZONE

# Telegram configuration
BOT_TOKEN = os.getenv('BOT_TOKEN') or os.getenv('TELEGRAM_BOT_TOKEN', '')
TELEGRAM_INITDATA_MAX_AGE = int(os.getenv('TELEGRAM_INITDATA_MAX_AGE', str(7 * 24 * 3600)))

# Saytning tashqi HTTPS manzili (Render avtomatik beradi). Webhook shu manzilga o'rnatiladi.
PUBLIC_URL = (os.getenv('PUBLIC_URL') or os.getenv('RENDER_EXTERNAL_URL') or '').rstrip('/')
# Mini App shu backend'ning o'zidan beriladi, shuning uchun alohida manzil shart emas
WEBAPP_URL = os.getenv('WEBAPP_URL') or (f'{PUBLIC_URL}/' if PUBLIC_URL else 'http://localhost:5173/')

# Mini App build fayllari (frontend: npm run build -> backend/webapp/)
WEBAPP_DIR = BASE_DIR / 'webapp'
WHITENOISE_ROOT = WEBAPP_DIR if WEBAPP_DIR.exists() else None

# Rasm yuklash chegarasi
DATA_UPLOAD_MAX_MEMORY_SIZE = 40 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 15 * 1024 * 1024

ADMIN_TELEGRAM_IDS = [int(i) for i in env_list('ADMIN_TELEGRAM_IDS') if i.lstrip('-').isdigit()]

# Bonus tizimi: tasdiqlangan bronlardan keshbek, keyingi bronlarda chegirma sifatida ishlatiladi
BONUS_ENABLED = os.getenv('BONUS_ENABLED', 'True').lower() in ('1', 'true', 'yes', 'on')
BONUS_MAX_REDEEM_PERCENT = int(os.getenv('BONUS_MAX_REDEEM_PERCENT', '50'))  # bron narxining necha foizigacha
BONUS_WELCOME = int(os.getenv('BONUS_WELCOME', '0'))  # birinchi tasdiqlangan bron uchun qo'shimcha sovg'a (so'm)
# Bot @username'i (ixtiyoriy — berilmasa getMe orqali aniqlanadi)
BOT_USERNAME = os.getenv('BOT_USERNAME', '')
