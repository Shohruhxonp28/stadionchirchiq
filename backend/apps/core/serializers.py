import re

from django.conf import settings

from django.urls import reverse
from rest_framework import serializers

from .models import Booking, Stadium, StadiumPhoto, TelegramUser
from .services import is_hour_past

PHONE_RE = re.compile(r'^\+?[\d\s\-()]{7,20}$')


def validate_phone(value: str) -> str:
    value = value.strip()
    if not PHONE_RE.match(value) or sum(ch.isdigit() for ch in value) < 7:
        raise serializers.ValidationError("Telefon raqami noto'g'ri. Masalan: +998 90 123 45 67")
    return value


class PhotoSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()

    class Meta:
        model = StadiumPhoto
        fields = ['id', 'url', 'width', 'height']

    def get_url(self, obj):
        return reverse('stadium-photo', args=[obj.pk])


class StadiumSerializer(serializers.ModelSerializer):
    photos = PhotoSerializer(many=True, read_only=True)

    class Meta:
        model = Stadium
        fields = [
            'id', 'name', 'address', 'description', 'price_per_hour', 'open_hour', 'close_hour',
            'size', 'roof', 'surface', 'phone', 'phone2', 'latitude', 'longitude', 'photos',
        ]


class AdminStadiumSerializer(StadiumSerializer):
    owner = serializers.SerializerMethodField()

    class Meta(StadiumSerializer.Meta):
        fields = StadiumSerializer.Meta.fields + [
            'owner_telegram_id', 'owner_name', 'owner', 'is_active', 'sort_order',
        ]

    def get_owner(self, obj):
        """Ega botga /start bosganmi (aks holda bot unga xabar yubora olmaydi)."""
        if not obj.owner_telegram_id:
            return None
        user = TelegramUser.objects.filter(telegram_id=obj.owner_telegram_id).first()
        return {'known': user is not None, 'full_name': user.full_name if user else '', 'username': user.username if user else ''}

    def validate_phone(self, value):
        return validate_phone(value)

    def validate_phone2(self, value):
        return validate_phone(value) if value.strip() else ''

    def validate(self, attrs):
        open_hour = attrs.get('open_hour', getattr(self.instance, 'open_hour', 8))
        close_hour = attrs.get('close_hour', getattr(self.instance, 'close_hour', 24))
        if close_hour <= open_hour:
            raise serializers.ValidationError({'close_hour': "Yopilish soati ochilish soatidan keyin bo'lishi kerak."})
        lat = attrs.get('latitude', getattr(self.instance, 'latitude', None))
        lng = attrs.get('longitude', getattr(self.instance, 'longitude', None))
        if (lat is None) != (lng is None):
            raise serializers.ValidationError({'latitude': 'Kenglik va uzunlik birga kiritilishi kerak.'})
        if lat is not None and not (-90 <= lat <= 90 and -180 <= lng <= 180):
            raise serializers.ValidationError({'latitude': "Koordinatalar noto'g'ri."})
        return attrs


class BookingStadiumSerializer(serializers.ModelSerializer):
    class Meta:
        model = Stadium
        fields = ['id', 'name', 'address', 'phone', 'phone2']


class BookingSerializer(serializers.ModelSerializer):
    stadium = BookingStadiumSerializer(read_only=True)
    hours = serializers.IntegerField(read_only=True)
    can_cancel = serializers.SerializerMethodField()
    payable = serializers.IntegerField(read_only=True)

    class Meta:
        model = Booking
        fields = [
            'id', 'stadium', 'date', 'start_hour', 'end_hour', 'hours', 'total_price', 'status',
            'customer_name', 'customer_phone', 'comment', 'created_at', 'can_cancel',
            'bonus_used', 'bonus_earned', 'payable',
        ]

    def get_can_cancel(self, obj):
        return obj.status in Booking.ACTIVE_STATUSES and not is_hour_past(obj.date, obj.start_hour)


class OwnerBookingSerializer(BookingSerializer):
    customer = serializers.SerializerMethodField()

    class Meta(BookingSerializer.Meta):
        fields = BookingSerializer.Meta.fields + ['customer']

    def get_customer(self, obj):
        return {'telegram_id': obj.user.telegram_id, 'username': obj.user.username, 'full_name': obj.user.full_name}


class BookingCreateSerializer(serializers.Serializer):
    stadium_id = serializers.IntegerField()
    date = serializers.DateField()
    start_hour = serializers.IntegerField(min_value=0, max_value=23)
    end_hour = serializers.IntegerField(min_value=1, max_value=24)
    customer_name = serializers.CharField(max_length=128)
    customer_phone = serializers.CharField(max_length=32, validators=[validate_phone])
    comment = serializers.CharField(max_length=300, required=False, allow_blank=True, default='')
    use_bonus = serializers.BooleanField(required=False, default=False)


class MeSerializer(serializers.ModelSerializer):
    is_admin = serializers.BooleanField(read_only=True)
    owned_stadiums = serializers.SerializerMethodField()
    bonus_max_redeem_percent = serializers.SerializerMethodField()

    class Meta:
        model = TelegramUser
        fields = [
            'telegram_id', 'first_name', 'last_name', 'username', 'phone', 'language', 'is_admin', 'owned_stadiums',
            'bonus_balance', 'bonus_max_redeem_percent',
        ]
        read_only_fields = ['telegram_id', 'first_name', 'last_name', 'username', 'bonus_balance']

    def get_bonus_max_redeem_percent(self, obj):
        return settings.BONUS_MAX_REDEEM_PERCENT if settings.BONUS_ENABLED else 0

    def get_owned_stadiums(self, obj):
        return list(Stadium.objects.filter(owner_telegram_id=obj.telegram_id).values('id', 'name'))

    def validate_phone(self, value):
        return validate_phone(value) if value.strip() else ''

    def validate_language(self, value):
        if value not in ('uz', 'ru'):
            raise serializers.ValidationError('uz yoki ru')
        return value
