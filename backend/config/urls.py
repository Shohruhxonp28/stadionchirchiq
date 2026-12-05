from django.conf import settings
from django.contrib import admin
from django.http import HttpResponse
from django.urls import include, path, re_path
from django.views.decorators.cache import never_cache
from django.views.decorators.clickjacking import xframe_options_exempt
from rest_framework.decorators import api_view
from rest_framework.response import Response

from config.telegram import WEBHOOK_PATH, telegram_webhook


@api_view(['GET'])
def health_check(request):
    return Response({
        'status': 'healthy',
        'platform': 'Stadion Chirchiq API',
        'telegram_bot': 'enabled' if settings.BOT_TOKEN else 'disabled',
        'webapp': (settings.WEBAPP_DIR / 'index.html').exists(),
    })


@never_cache
@xframe_options_exempt  # Telegram Web Mini App'ni iframe ichida ochadi
def webapp_index(request):
    """React Mini App (frontend build natijasi: backend/webapp/)."""
    index = settings.WEBAPP_DIR / 'index.html'
    if not index.exists():
        return HttpResponse(
            'Mini App build topilmadi. Lokal: cd frontend && npm run build',
            status=503, content_type='text/plain; charset=utf-8',
        )
    return HttpResponse(index.read_bytes(), content_type='text/html; charset=utf-8')


urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/health/', health_check, name='health-check'),
    path('api/', include('core.urls')),
    path(WEBHOOK_PATH, telegram_webhook, name='telegram-webhook'),
    # Qolgan barcha manzillar — Mini App (assets/ fayllarini WhiteNoise beradi)
    re_path(r'^(?!api/|admin/|static/|telegram/).*$', webapp_index, name='webapp'),
]
