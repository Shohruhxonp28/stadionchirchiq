from rest_framework.permissions import BasePermission


class IsTelegramUser(BasePermission):
    message = "Ilovani Telegram bot orqali oching."

    def has_permission(self, request, view):
        return bool(getattr(request.user, 'is_authenticated', False) and hasattr(request.user, 'telegram_id'))


class IsPlatformAdmin(IsTelegramUser):
    message = "Bu bo'lim faqat adminlar uchun."

    def has_permission(self, request, view):
        return super().has_permission(request, view) and request.user.is_admin
