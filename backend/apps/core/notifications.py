"""Bot orqali yuboriladigan xabarlar: stadion egasiga bron so'rovi, mijozga javob."""
import logging
from html import escape

from django.conf import settings

from . import telegram_api as tg
from .models import Booking, Stadium

logger = logging.getLogger(__name__)

WEEKDAYS = {
    'uz': ['Dushanba', 'Seshanba', 'Chorshanba', 'Payshanba', 'Juma', 'Shanba', 'Yakshanba'],
    'ru': ['Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота', 'Воскресенье'],
}

OWNER_STATUS_LINE = {
    Booking.Status.PENDING: "⏳ <b>Javobingiz kutilmoqda</b>",
    Booking.Status.CONFIRMED: '✅ <b>Tasdiqlandi</b>',
    Booking.Status.REJECTED: '❌ <b>Rad etildi</b>',
    Booking.Status.CANCELLED: '🚫 <b>Bekor qilindi</b>',
}


def money(value: int) -> str:
    return f'{value:,}'.replace(',', ' ')


def format_date(booking: Booking, lang: str = 'uz') -> str:
    return f'{booking.date:%d.%m.%Y} ({WEEKDAYS[lang][booking.date.weekday()]})'


def owner_recipients(stadium: Stadium) -> list[int]:
    """Stadion egasi; egasi biriktirilmagan bo'lsa — platforma adminlari."""
    if stadium.owner_telegram_id:
        return [stadium.owner_telegram_id]
    return list(settings.ADMIN_TELEGRAM_IDS)


def owner_text(booking: Booking) -> str:
    lines = [
        f"🆕 <b>Bron so'rovi #{booking.pk}</b>",
        '',
        f'🏟 {escape(booking.stadium.name)}',
        f'📅 {format_date(booking)}',
        f'🕐 {booking.time_range} ({booking.hours} soat)',
        f"💰 {money(booking.total_price)} so'm",
    ]
    if booking.bonus_used:
        lines += [
            f"🎁 Mijoz bonusi: −{money(booking.bonus_used)} so'm",
            f"💵 <b>Mijoz to'laydi: {money(booking.payable)} so'm</b>",
        ]
    lines += [
        '',
        f'👤 {escape(booking.customer_name)}',
        f'📞 {escape(booking.customer_phone)}',
    ]
    if booking.user.username:
        lines.append(f'💬 @{escape(booking.user.username)}')
    if booking.comment:
        lines.append(f'📝 {escape(booking.comment)}')
    lines += ['', OWNER_STATUS_LINE[booking.status]]
    return '\n'.join(lines)


def owner_keyboard(booking: Booking) -> dict | None:
    rows = []
    if booking.status == Booking.Status.PENDING:
        rows.append([
            {'text': '✅ Tasdiqlash', 'callback_data': f'bk:ok:{booking.pk}'},
            {'text': '❌ Rad etish', 'callback_data': f'bk:no:{booking.pk}'},
        ])
    elif booking.status == Booking.Status.CONFIRMED:
        rows.append([{'text': '🚫 Bekor qilish', 'callback_data': f'bk:cancel:{booking.pk}'}])
    return {'inline_keyboard': rows} if rows else None


def customer_text(booking: Booking, event: str) -> str:
    lang = booking.user.language if booking.user.language in ('uz', 'ru') else 'uz'
    head = {
        'uz': {
            'created': "📨 <b>So'rovingiz yuborildi!</b>\nStadion egasi tasdiqlagach, shu yerda xabar olasiz.",
            Booking.Status.CONFIRMED: '✅ <b>Broningiz tasdiqlandi!</b>\nO\'yiningiz yaxshi o\'tsin! ⚽',
            Booking.Status.REJECTED: "❌ <b>Afsuski, broningiz rad etildi.</b>\nBoshqa vaqtni tanlab ko'ring.",
            Booking.Status.CANCELLED: '🚫 <b>Broningiz stadion tomonidan bekor qilindi.</b>',
            'self_cancelled': '🚫 <b>Broningiz bekor qilindi.</b>',
        },
        'ru': {
            'created': '📨 <b>Заявка отправлена!</b>\nКогда владелец стадиона подтвердит, вы получите сообщение здесь.',
            Booking.Status.CONFIRMED: '✅ <b>Ваша бронь подтверждена!</b>\nХорошей игры! ⚽',
            Booking.Status.REJECTED: '❌ <b>К сожалению, бронь отклонена.</b>\nПопробуйте выбрать другое время.',
            Booking.Status.CANCELLED: '🚫 <b>Бронь отменена стадионом.</b>',
            'self_cancelled': '🚫 <b>Бронь отменена.</b>',
        },
    }[lang][event]
    hours_word = 'soat' if lang == 'uz' else 'ч.'
    currency = "so'm" if lang == 'uz' else 'сум'
    stadium = booking.stadium
    lines = [
        head, '',
        f'🏟 {escape(stadium.name)}',
        f'📍 {escape(stadium.address)}',
        f'📅 {format_date(booking, lang)}',
        f'🕐 {booking.time_range} ({booking.hours} {hours_word})',
        f'💰 {money(booking.total_price)} {currency}',
    ]
    if booking.bonus_used:
        if lang == 'uz':
            lines.append(f"🎁 Bonus: −{money(booking.bonus_used)} so'm → to'lanadi <b>{money(booking.payable)} so'm</b>")
        else:
            lines.append(f'🎁 Бонус: −{money(booking.bonus_used)} сум → к оплате <b>{money(booking.payable)} сум</b>')
    lines.append(f'📞 {escape(stadium.phone)}')
    if event == Booking.Status.CONFIRMED and booking.bonus_earned:
        balance = money(booking.user.bonus_balance)
        lines += ['', (
            f"🎁 <b>+{money(booking.bonus_earned)} so'm bonus</b> hisobingizga tushdi! Balans: {balance} so'm"
            if lang == 'uz' else
            f'🎁 <b>+{money(booking.bonus_earned)} сум бонусов</b> начислено! Баланс: {balance} сум'
        )]
    if event in (Booking.Status.REJECTED, Booking.Status.CANCELLED, 'self_cancelled') and booking.bonus_used:
        lines += ['', (
            f"↩️ Ishlatilgan {money(booking.bonus_used)} so'm bonus hisobingizga qaytarildi."
            if lang == 'uz' else
            f'↩️ Использованные {money(booking.bonus_used)} сум бонусов возвращены на счёт.'
        )]
    return '\n'.join(lines)


def customer_keyboard(booking: Booking) -> dict | None:
    text = '📋 Buyurtmalarim' if booking.user.language != 'ru' else '📋 Мои брони'
    button = tg.webapp_button(text, '?tab=bookings')
    return {'inline_keyboard': [[button]]} if button else None


def booking_created(booking_id: int) -> None:
    booking = Booking.objects.select_related('stadium', 'user').get(pk=booking_id)
    sent = None
    for chat_id in owner_recipients(booking.stadium):
        result = tg.send_message(chat_id, owner_text(booking), owner_keyboard(booking))
        if result and sent is None:
            sent = result
    if sent:
        Booking.objects.filter(pk=booking.pk).update(
            owner_chat_id=sent['chat']['id'], owner_message_id=sent['message_id']
        )
    else:
        logger.warning("Bron #%s haqida stadion egasiga xabar yetkazilmadi", booking.pk)
    tg.send_message(booking.user.telegram_id, customer_text(booking, 'created'), customer_keyboard(booking))


def booking_status_changed(booking_id: int, *, by: str) -> None:
    booking = Booking.objects.select_related('stadium', 'user').get(pk=booking_id)

    # Egadagi xabarni yangilaymiz (tugmalarni olib tashlab, natijani ko'rsatamiz)
    if booking.owner_chat_id and booking.owner_message_id:
        tg.edit_message(booking.owner_chat_id, booking.owner_message_id, owner_text(booking), owner_keyboard(booking))

    if by == 'customer':
        if booking.status == Booking.Status.CANCELLED:
            for chat_id in owner_recipients(booking.stadium):
                tg.send_message(
                    chat_id,
                    f"🚫 <b>Mijoz bronni bekor qildi</b> #{booking.pk}\n\n"
                    f'🏟 {escape(booking.stadium.name)}\n📅 {format_date(booking)}\n🕐 {booking.time_range}\n'
                    f'👤 {escape(booking.customer_name)}, {escape(booking.customer_phone)}\n\n'
                    "Bu vaqt yana bo'sh.",
                )
            tg.send_message(booking.user.telegram_id, customer_text(booking, 'self_cancelled'))
        return

    tg.send_message(booking.user.telegram_id, customer_text(booking, booking.status), customer_keyboard(booking))


def owner_linked(stadium: Stadium) -> bool:
    """Admin stadionga egani biriktirganda egaga xabar yuboradi. Yetib borsa True."""
    if not stadium.owner_telegram_id:
        return False
    text = (
        f'🏟 <b>Siz «{escape(stadium.name)}» stadioniga ega sifatida biriktirildingiz.</b>\n\n'
        "Endi bu stadionga kelgan bron so'rovlari shu yerga keladi — "
        'ularni bitta tugma bilan tasdiqlashingiz yoki rad etishingiz mumkin.'
    )
    button = tg.webapp_button("📋 Bron so'rovlari", '?tab=owner')
    return tg.send_message(stadium.owner_telegram_id, text, {'inline_keyboard': [[button]]} if button else None) is not None
