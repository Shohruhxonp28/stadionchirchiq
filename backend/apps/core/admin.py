from django.contrib import admin
from django.db import transaction

from . import bonus
from .models import BonusTransaction, Booking, Stadium, StadiumPhoto, TelegramUser


class StadiumPhotoInline(admin.TabularInline):
    model = StadiumPhoto
    fields = ['sort_order', 'width', 'height', 'created_at']
    readonly_fields = ['width', 'height', 'created_at']
    extra = 0


@admin.register(Stadium)
class StadiumAdmin(admin.ModelAdmin):
    list_display = ['name', 'address', 'price_per_hour', 'working_hours', 'owner_telegram_id', 'is_active']
    list_filter = ['is_active', 'roof', 'surface']
    search_fields = ['name', 'address', 'phone']
    inlines = [StadiumPhotoInline]


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ['id', 'stadium', 'date', 'time_range', 'customer_name', 'customer_phone', 'total_price',
                    'bonus_used', 'bonus_earned', 'status']
    list_filter = ['status', 'stadium', 'date']
    search_fields = ['customer_name', 'customer_phone']
    raw_id_fields = ['user']
    exclude = ['owner_chat_id', 'owner_message_id']
    readonly_fields = ['bonus_used', 'bonus_earned']


@admin.register(TelegramUser)
class TelegramUserAdmin(admin.ModelAdmin):
    list_display = ['telegram_id', 'first_name', 'last_name', 'username', 'phone', 'bonus_balance', 'language', 'created_at']
    search_fields = ['telegram_id', 'first_name', 'username', 'phone']
    readonly_fields = ['bonus_balance']


@admin.register(BonusTransaction)
class BonusTransactionAdmin(admin.ModelAdmin):
    """Qo'lda bonus berish: yangi amal qo'shing (manfiy summa — ayirish)."""

    list_display = ['created_at', 'user', 'kind', 'amount', 'booking', 'note']
    list_filter = ['kind']
    search_fields = ['user__telegram_id', 'user__first_name', 'user__username']
    raw_id_fields = ['user', 'booking']

    def get_fields(self, request, obj=None):
        return ['user', 'amount', 'note'] if obj is None else ['user', 'kind', 'amount', 'booking', 'note', 'created_at']

    def get_readonly_fields(self, request, obj=None):
        return [] if obj is None else ['user', 'kind', 'amount', 'booking', 'note', 'created_at']

    def save_model(self, request, obj, form, change):
        if change:
            return
        with transaction.atomic():
            bonus.grant(obj.user, obj.amount, obj.note or f'Admin: {request.user}')
        # grant() amalni o'zi yaratadi — admin keyingi sahifada ro'yxatga qaytadi
        latest = obj.user.bonus_transactions.first()
        if latest:
            obj.pk = latest.pk

    def has_delete_permission(self, request, obj=None):
        return False
