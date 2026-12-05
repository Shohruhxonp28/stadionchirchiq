from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class TelegramUser(models.Model):
    """Mini App / bot foydalanuvchisi (Telegram akkaunti bo'yicha)."""

    telegram_id = models.BigIntegerField('Telegram ID', unique=True)
    first_name = models.CharField('Ism', max_length=128, blank=True)
    last_name = models.CharField('Familiya', max_length=128, blank=True)
    username = models.CharField(max_length=64, blank=True)
    phone = models.CharField('Telefon', max_length=32, blank=True)
    language = models.CharField('Til', max_length=2, default='uz')
    bonus_balance = models.PositiveIntegerField('Bonus balansi', default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # DRF'da request.user sifatida ishlatish uchun
    is_authenticated = True
    is_anonymous = False

    class Meta:
        verbose_name = 'Telegram foydalanuvchi'
        verbose_name_plural = 'Telegram foydalanuvchilar'

    def __str__(self):
        return f'{self.full_name} ({self.telegram_id})'

    @property
    def full_name(self) -> str:
        name = ' '.join(p for p in (self.first_name, self.last_name) if p)
        return name or (f'@{self.username}' if self.username else str(self.telegram_id))

    @property
    def is_admin(self) -> bool:
        return self.telegram_id in settings.ADMIN_TELEGRAM_IDS


class Stadium(models.Model):
    class Roof(models.TextChoices):
        OPEN = 'open', 'Ochiq'
        COVERED = 'covered', 'Yopiq'

    class Surface(models.TextChoices):
        ARTIFICIAL = 'artificial', "Sun'iy"
        NATURAL = 'natural', 'Tabiiy'

    name = models.CharField('Nomi', max_length=200)
    address = models.CharField('Manzil', max_length=255)
    description = models.TextField('Maydon haqida', blank=True)
    price_per_hour = models.PositiveIntegerField("Narx (so'm/soat)")
    open_hour = models.PositiveSmallIntegerField(
        'Ochilish soati', default=8, validators=[MaxValueValidator(23)]
    )
    close_hour = models.PositiveSmallIntegerField(
        'Yopilish soati', default=24, validators=[MinValueValidator(1), MaxValueValidator(24)],
        help_text='24 = yarim tun',
    )
    size = models.CharField("O'lchami", max_length=32, blank=True, help_text='Masalan: 6x6, 40x20')
    roof = models.CharField('Tomi', max_length=16, choices=Roof.choices, default=Roof.OPEN)
    surface = models.CharField('Chim turi', max_length=16, choices=Surface.choices, default=Surface.ARTIFICIAL)
    phone = models.CharField('Telefon', max_length=32)
    phone2 = models.CharField('Qo\'shimcha telefon', max_length=32, blank=True)
    latitude = models.DecimalField('Kenglik', max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField('Uzunlik', max_digits=9, decimal_places=6, null=True, blank=True)
    owner_telegram_id = models.BigIntegerField(
        'Egasi (Telegram ID)', null=True, blank=True, db_index=True,
        help_text="Bron so'rovlari shu Telegram akkauntga yuboriladi",
    )
    owner_name = models.CharField('Egasining ismi', max_length=128, blank=True)
    # Egani taklif havolasi orqali ulash uchun bir martalik kod (t.me/<bot>?start=own_<kod>)
    owner_invite_token = models.CharField(max_length=32, blank=True, db_index=True, editable=False)
    is_active = models.BooleanField('Faol', default=True)
    sort_order = models.IntegerField('Tartib', default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['sort_order', 'id']
        verbose_name = 'Stadion'
        verbose_name_plural = 'Stadionlar'

    def __str__(self):
        return self.name

    def clean(self):
        if self.close_hour <= self.open_hour:
            raise ValidationError({'close_hour': "Yopilish soati ochilish soatidan keyin bo'lishi kerak."})

    @property
    def working_hours(self) -> str:
        return f'{self.open_hour:02d}:00 – {self.close_hour:02d}:00'


class StadiumPhoto(models.Model):
    """Rasm ma'lumotlar bazasida saqlanadi — Render'ning vaqtinchalik diskida yo'qolmaydi."""

    stadium = models.ForeignKey(Stadium, on_delete=models.CASCADE, related_name='photos')
    data = models.BinaryField()
    content_type = models.CharField(max_length=32, default='image/jpeg')
    width = models.PositiveIntegerField(default=0)
    height = models.PositiveIntegerField(default=0)
    sort_order = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['sort_order', 'id']
        verbose_name = 'Rasm'
        verbose_name_plural = 'Rasmlar'


class Booking(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Kutilmoqda'
        CONFIRMED = 'confirmed', 'Tasdiqlangan'
        REJECTED = 'rejected', 'Rad etilgan'
        CANCELLED = 'cancelled', 'Bekor qilingan'

    # Vaqtni band qiladigan holatlar
    ACTIVE_STATUSES = (Status.PENDING, Status.CONFIRMED)

    stadium = models.ForeignKey(Stadium, on_delete=models.CASCADE, related_name='bookings')
    user = models.ForeignKey(TelegramUser, on_delete=models.CASCADE, related_name='bookings')
    date = models.DateField('Sana')
    start_hour = models.PositiveSmallIntegerField('Boshlanish soati')
    end_hour = models.PositiveSmallIntegerField('Tugash soati')
    customer_name = models.CharField('Mijoz ismi', max_length=128)
    customer_phone = models.CharField('Mijoz telefoni', max_length=32)
    comment = models.CharField('Izoh', max_length=300, blank=True)
    total_price = models.PositiveIntegerField("Jami narx (so'm)")
    status = models.CharField('Holat', max_length=16, choices=Status.choices, default=Status.PENDING, db_index=True)
    bonus_used = models.PositiveIntegerField("Ishlatilgan bonus (so'm)", default=0)
    bonus_earned = models.PositiveIntegerField("Yig'ilgan bonus (so'm)", default=0)
    # Egaga yuborilgan xabar (holat o'zgarganda tahrirlash uchun)
    owner_chat_id = models.BigIntegerField(null=True, blank=True)
    owner_message_id = models.BigIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date', '-start_hour']
        indexes = [models.Index(fields=['stadium', 'date'])]
        verbose_name = 'Bron'
        verbose_name_plural = 'Bronlar'

    def __str__(self):
        return f'#{self.pk} {self.stadium} {self.date} {self.time_range}'

    @property
    def hours(self) -> int:
        return self.end_hour - self.start_hour

    @property
    def time_range(self) -> str:
        return f'{self.start_hour:02d}:00–{self.end_hour:02d}:00'

    @property
    def payable(self) -> int:
        """Mijoz stadionga to'laydigan summa (bonus chegirmasidan keyin)."""
        return self.total_price - self.bonus_used


class BonusTransaction(models.Model):
    """Bonus balansidagi har bir o'zgarish (tarix uchun)."""

    class Kind(models.TextChoices):
        EARN = 'earn', "Yig'ildi"
        SPEND = 'spend', 'Ishlatildi'
        REFUND = 'refund', 'Qaytarildi'
        REVOKE = 'revoke', 'Bekor qilindi'
        MANUAL = 'manual', 'Admin tomonidan'

    user = models.ForeignKey(TelegramUser, on_delete=models.CASCADE, related_name='bonus_transactions')
    booking = models.ForeignKey(Booking, on_delete=models.SET_NULL, null=True, blank=True, related_name='bonus_transactions')
    kind = models.CharField('Turi', max_length=16, choices=Kind.choices)
    amount = models.IntegerField("Summa (so'm)", help_text="Musbat — qo'shildi, manfiy — ayirildi")
    note = models.CharField('Izoh', max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']
        verbose_name = 'Bonus amali'
        verbose_name_plural = 'Bonus amallari'

    def __str__(self):
        return f'{self.user} {self.amount:+}'
