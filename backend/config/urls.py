from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from rest_framework.decorators import api_view
from rest_framework.response import Response

from config.telegram import WEBHOOK_PATH, telegram_webhook

@api_view(['GET'])
def health_check(request):
    return Response({
        'status': 'healthy',
        'platform': 'Stadion Chirchiq API',
        'version': '1.0.0',
        'city_scope': 'Chirchiq (Multi-City Architecture)',
        'languages': ['uz', 'ru'],
        'telegram_bot': 'enabled' if settings.BOT_TOKEN else 'disabled',
    })

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/health/', health_check, name='health-check'),
    path(WEBHOOK_PATH, telegram_webhook, name='telegram-webhook'),
]

# Serve media files in development (static fayllarni runserver o'zi beradi)
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
