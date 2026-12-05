"""Bonus (keshbek) tizimi.

* Mijozning broni tasdiqlanganda to'lagan summasining bir foizi bonus balansiga tushadi.
* Foiz darajaga bog'liq: daraja jami o'ynalgan (tasdiqlangan) soatlar bilan oshadi.
* Bonusni keyingi bronda narxning BONUS_MAX_REDEEM_PERCENT foizigacha chegirma sifatida ishlatish mumkin.
* Bron rad etilsa yoki bekor qilinsa — ishlatilgan bonus qaytadi, yig'ilgani esa qaytarib olinadi.
"""
from django.conf import settings
from django.db.models import F, Sum

from .models import BonusTransaction, Booking, TelegramUser

# (kod, kerakli soat, keshbek foizi, nomi uz, nomi ru)
LEVELS = [
    ('bronze', 0, 3, 'Bronza', 'Бронза'),
    ('silver', 10, 5, 'Kumush', 'Серебро'),
    ('gold', 30, 7, 'Oltin', 'Золото'),
    ('platinum', 60, 10, 'Platina', 'Платина'),
]


def enabled() -> bool:
    return settings.BONUS_ENABLED


def level_info(index: int) -> dict:
    code, hours, percent, uz, ru = LEVELS[index]
    return {'code': code, 'hours': hours, 'percent': percent, 'name': {'uz': uz, 'ru': ru}}


def level_index(hours: int) -> int:
    index = 0
    for i, (_, need, *_rest) in enumerate(LEVELS):
        if hours >= need:
            index = i
    return index


def hours_played(user: TelegramUser, exclude_booking_id: int | None = None) -> int:
    qs = Booking.objects.filter(user=user, status=Booking.Status.CONFIRMED)
    if exclude_booking_id:
        qs = qs.exclude(pk=exclude_booking_id)
    return qs.aggregate(h=Sum(F('end_hour') - F('start_hour')))['h'] or 0


def max_redeem(balance: int, total_price: int) -> int:
    if not enabled():
        return 0
    return max(0, min(balance, total_price * settings.BONUS_MAX_REDEEM_PERCENT // 100))


def _add(user_id: int, amount: int, kind: str, booking: Booking | None = None, note: str = '') -> int:
    """Balansni o'zgartiradi (manfiy bo'lib ketmaydi). Haqiqatda o'zgargan summani qaytaradi.
    Chaqiruvchi tranzaksiya ichida bo'lishi kerak."""
    if amount == 0:
        return 0
    user = TelegramUser.objects.select_for_update().only('bonus_balance').get(pk=user_id)
    if amount < 0:
        amount = -min(-amount, user.bonus_balance)
        if amount == 0:
            return 0
    TelegramUser.objects.filter(pk=user_id).update(bonus_balance=F('bonus_balance') + amount)
    BonusTransaction.objects.create(user_id=user_id, booking=booking, kind=kind, amount=amount, note=note)
    return amount


def grant(user: TelegramUser, amount: int, note: str = '') -> int:
    """Admin tomonidan qo'lda bonus qo'shish/ayirish."""
    return _add(user.pk, amount, BonusTransaction.Kind.MANUAL, note=note)


def spend_for_booking(booking: Booking, amount: int) -> None:
    """Bron yaratilganda chegirma sifatida bonus ishlatish (summa oldindan tekshirilgan)."""
    if amount > 0:
        _add(booking.user_id, -amount, BonusTransaction.Kind.SPEND, booking)


def on_status_changed(booking: Booking, old_status: str) -> None:
    """Bron holati o'zgarganidan keyin bonuslarni hisoblaydi (tranzaksiya ichida)."""
    new_status = booking.status
    if new_status == Booking.Status.CONFIRMED and enabled():
        previous_hours = hours_played(booking.user, exclude_booking_id=booking.pk)
        percent = LEVELS[level_index(previous_hours)][2]
        earned = booking.payable * percent // 100
        if previous_hours == 0 and settings.BONUS_WELCOME > 0:
            earned += settings.BONUS_WELCOME
        if earned > 0:
            earned = _add(booking.user_id, earned, BonusTransaction.Kind.EARN, booking, f'{percent}% keshbek')
            booking.bonus_earned = earned
            booking.save(update_fields=['bonus_earned', 'updated_at'])
        return

    if new_status in (Booking.Status.REJECTED, Booking.Status.CANCELLED):
        if booking.bonus_used:
            _add(booking.user_id, booking.bonus_used, BonusTransaction.Kind.REFUND, booking)
        if old_status == Booking.Status.CONFIRMED and booking.bonus_earned:
            _add(booking.user_id, -booking.bonus_earned, BonusTransaction.Kind.REVOKE, booking)
            booking.bonus_earned = 0
            booking.save(update_fields=['bonus_earned', 'updated_at'])


def summary(user: TelegramUser) -> dict:
    hours = hours_played(user)
    index = level_index(hours)
    nxt = level_info(index + 1) if index + 1 < len(LEVELS) else None
    if nxt:
        nxt['hours_left'] = nxt['hours'] - hours
    history = [
        {
            'id': tx.pk, 'kind': tx.kind, 'amount': tx.amount, 'note': tx.note,
            'created_at': tx.created_at.isoformat(),
            'stadium': tx.booking.stadium.name if tx.booking_id else None,
            'booking_id': tx.booking_id,
        }
        for tx in user.bonus_transactions.select_related('booking__stadium')[:50]
    ]
    user.refresh_from_db(fields=['bonus_balance'])
    return {
        'enabled': enabled(),
        'balance': user.bonus_balance,
        'hours_played': hours,
        'level': level_info(index),
        'next_level': nxt,
        'levels': [level_info(i) for i in range(len(LEVELS))],
        'max_redeem_percent': settings.BONUS_MAX_REDEEM_PERCENT,
        'welcome_bonus': settings.BONUS_WELCOME,
        'history': history,
    }
