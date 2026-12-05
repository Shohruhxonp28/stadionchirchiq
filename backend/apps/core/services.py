"""Bron qilish biznes-logikasi: bo'sh vaqtlar, bron yaratish, holatni o'zgartirish."""
from datetime import date, timedelta

from django.db import transaction
from django.utils import timezone

from . import bonus
from .models import Booking, Stadium, TelegramUser

MAX_DAYS_AHEAD = 30          # necha kun oldindan bron qilish mumkin
MAX_HOURS_PER_BOOKING = 6    # bitta bronda ko'pi bilan necha soat
MAX_PENDING_PER_USER = 5     # spamning oldini olish


class BookingError(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


def now_local():
    return timezone.localtime()


def is_hour_past(day: date, hour: int) -> bool:
    """Boshlangan (yoki o'tgan) soatni bron qilib bo'lmaydi."""
    now = now_local()
    return day < now.date() or (day == now.date() and hour <= now.hour)


def get_slots(stadium: Stadium, day: date) -> list[dict]:
    bookings = list(
        stadium.bookings.filter(date=day, status__in=Booking.ACTIVE_STATUSES)
        .only('start_hour', 'end_hour', 'status')
    )
    slots = []
    for hour in range(stadium.open_hour, stadium.close_hour):
        status = 'free'
        for booking in bookings:
            if booking.start_hour <= hour < booking.end_hour:
                status = 'booked' if booking.status == Booking.Status.CONFIRMED else 'pending'
                break
        if status == 'free' and is_hour_past(day, hour):
            status = 'past'
        slots.append({'hour': hour, 'status': status})
    return slots


def validate_day(day: date) -> None:
    today = now_local().date()
    if day < today:
        raise BookingError("O'tgan sanaga bron qilib bo'lmaydi.")
    if day > today + timedelta(days=MAX_DAYS_AHEAD):
        raise BookingError(f'Faqat {MAX_DAYS_AHEAD} kun oldinga bron qilish mumkin.')


@transaction.atomic
def create_booking(*, user: TelegramUser, stadium_id: int, day: date, start_hour: int, end_hour: int,
                   customer_name: str, customer_phone: str, comment: str = '', use_bonus: bool = False) -> Booking:
    # Stadion qatorini qulflaymiz — bir vaqtning o'zida ikki kishi bitta vaqtni olmasligi uchun
    stadium = Stadium.objects.select_for_update().filter(pk=stadium_id, is_active=True).first()
    if stadium is None:
        raise BookingError('Stadion topilmadi.')

    validate_day(day)
    if not (stadium.open_hour <= start_hour < end_hour <= stadium.close_hour):
        raise BookingError(
            f'Stadion {stadium.open_hour:02d}:00 dan {stadium.close_hour:02d}:00 gacha ishlaydi.'
        )
    if end_hour - start_hour > MAX_HOURS_PER_BOOKING:
        raise BookingError(f'Bir martada ko\'pi bilan {MAX_HOURS_PER_BOOKING} soat bron qilish mumkin.')
    if is_hour_past(day, start_hour):
        raise BookingError('Bu vaqt o\'tib ketgan.')

    overlap = Booking.objects.filter(
        stadium=stadium, date=day, status__in=Booking.ACTIVE_STATUSES,
        start_hour__lt=end_hour, end_hour__gt=start_hour,
    ).exists()
    if overlap:
        raise BookingError('Tanlangan vaqt band. Iltimos, boshqa vaqtni tanlang.')

    pending = Booking.objects.filter(user=user, status=Booking.Status.PENDING).count()
    if pending >= MAX_PENDING_PER_USER:
        raise BookingError("Sizda tasdiqlanmagan so'rovlar juda ko'p. Avval ularning javobini kuting.")

    total_price = stadium.price_per_hour * (end_hour - start_hour)
    bonus_used = 0
    if use_bonus:
        balance = TelegramUser.objects.select_for_update().get(pk=user.pk).bonus_balance
        bonus_used = bonus.max_redeem(balance, total_price)

    booking = Booking.objects.create(
        stadium=stadium, user=user, date=day, start_hour=start_hour, end_hour=end_hour,
        customer_name=customer_name.strip()[:128], customer_phone=customer_phone.strip()[:32],
        comment=comment.strip()[:300], total_price=total_price, bonus_used=bonus_used,
    )
    bonus.spend_for_booking(booking, bonus_used)
    if not user.phone:
        user.phone = booking.customer_phone
        user.save(update_fields=['phone', 'updated_at'])

    from . import notifications
    transaction.on_commit(lambda: notifications.booking_created(booking.pk))
    return booking


def can_manage(user_telegram_id: int, booking: Booking) -> bool:
    """Bron holatini stadion egasi yoki platforma admini o'zgartira oladi."""
    from django.conf import settings
    return (
        user_telegram_id in settings.ADMIN_TELEGRAM_IDS
        or (booking.stadium.owner_telegram_id is not None and booking.stadium.owner_telegram_id == user_telegram_id)
    )


# Ruxsat etilgan holat o'zgarishlari
TRANSITIONS = {
    Booking.Status.PENDING: {Booking.Status.CONFIRMED, Booking.Status.REJECTED, Booking.Status.CANCELLED},
    Booking.Status.CONFIRMED: {Booking.Status.CANCELLED},
}


@transaction.atomic
def change_status(booking_id: int, new_status: str, *, by: str) -> Booking:
    """by: 'owner' (stadion egasi/admin) yoki 'customer' (mijoz)."""
    booking = Booking.objects.select_for_update().select_related('stadium', 'user').filter(pk=booking_id).first()
    if booking is None:
        raise BookingError('Bron topilmadi.')
    if new_status not in TRANSITIONS.get(booking.status, set()):
        label = Booking.Status(booking.status).label.lower()
        raise BookingError(f'Bu bron allaqachon {label}.')
    if new_status == Booking.Status.CANCELLED and by == 'customer' and is_hour_past(booking.date, booking.start_hour):
        raise BookingError("Boshlangan yoki o'tgan bronni bekor qilib bo'lmaydi.")

    old_status = booking.status
    booking.status = new_status
    booking.save(update_fields=['status', 'updated_at'])
    bonus.on_status_changed(booking, old_status)

    from . import notifications
    transaction.on_commit(lambda: notifications.booking_status_changed(booking.pk, by=by))
    return booking
