import secrets
from datetime import date

from django.db import transaction
from django.db.models import Max, Min, Prefetch
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from . import bonus, notifications
from . import telegram_api as tg
from .images import InvalidImage, process_upload
from .models import Booking, Stadium, StadiumPhoto
from .permissions import IsPlatformAdmin, IsTelegramUser
from .serializers import (
    AdminStadiumSerializer,
    BookingCreateSerializer,
    BookingSerializer,
    MeSerializer,
    OwnerBookingSerializer,
    StadiumSerializer,
)
from .services import BookingError, can_manage, change_status, create_booking, get_slots, now_local, validate_day


def stadium_queryset():
    # Rasm baytlarini ro'yxatda yuklamaymiz — ular alohida /api/photos/<id>/ orqali olinadi
    return Stadium.objects.prefetch_related(Prefetch('photos', queryset=StadiumPhoto.objects.defer('data')))


def error(message: str, code=status.HTTP_400_BAD_REQUEST):
    return Response({'detail': message}, status=code)


# ------------------------------------------------------------------ ommaviy

@api_view(['GET'])
def stadium_list(request):
    return Response(StadiumSerializer(stadium_queryset().filter(is_active=True), many=True).data)


@api_view(['GET'])
def stadium_detail(request, pk):
    stadium = get_object_or_404(stadium_queryset(), pk=pk, is_active=True)
    return Response(StadiumSerializer(stadium).data)


@api_view(['GET'])
def stadium_slots(request, pk):
    stadium = get_object_or_404(Stadium, pk=pk, is_active=True)
    raw = request.query_params.get('date')
    try:
        day = date.fromisoformat(raw) if raw else now_local().date()
        validate_day(day)
    except ValueError:
        return error("Sana noto'g'ri (YYYY-MM-DD).")
    except BookingError as exc:
        return error(exc.message)
    return Response({
        'date': day.isoformat(),
        'open_hour': stadium.open_hour,
        'close_hour': stadium.close_hour,
        'price_per_hour': stadium.price_per_hour,
        'slots': get_slots(stadium, day),
    })


def photo_view(request, pk):
    photo = StadiumPhoto.objects.filter(pk=pk).only('data', 'content_type').first()
    if photo is None:
        raise Http404
    response = HttpResponse(bytes(photo.data), content_type=photo.content_type)
    # Rasm o'zgarmaydi (yangisi yangi id oladi), shuning uchun uzoq keshlanadi
    response['Cache-Control'] = 'public, max-age=31536000, immutable'
    return response


# ------------------------------------------------------------------ foydalanuvchi

@api_view(['GET', 'PATCH'])
@permission_classes([IsTelegramUser])
def me(request):
    if request.method == 'PATCH':
        serializer = MeSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
    return Response(MeSerializer(request.user).data)


@api_view(['GET', 'POST'])
@permission_classes([IsTelegramUser])
def bookings(request):
    if request.method == 'GET':
        qs = Booking.objects.filter(user=request.user).select_related('stadium')[:100]
        return Response(BookingSerializer(qs, many=True).data)

    serializer = BookingCreateSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    try:
        booking = create_booking(
            user=request.user, stadium_id=data['stadium_id'], day=data['date'],
            start_hour=data['start_hour'], end_hour=data['end_hour'],
            customer_name=data['customer_name'], customer_phone=data['customer_phone'], comment=data['comment'],
            use_bonus=data['use_bonus'],
        )
    except BookingError as exc:
        return error(exc.message, status.HTTP_409_CONFLICT)
    return Response(BookingSerializer(booking).data, status=status.HTTP_201_CREATED)


@api_view(['GET'])
@permission_classes([IsTelegramUser])
def bonus_summary(request):
    return Response(bonus.summary(request.user))


@api_view(['POST'])
@permission_classes([IsTelegramUser])
def booking_cancel(request, pk):
    booking = get_object_or_404(Booking, pk=pk, user=request.user)
    try:
        booking = change_status(booking.pk, Booking.Status.CANCELLED, by='customer')
    except BookingError as exc:
        return error(exc.message, status.HTTP_409_CONFLICT)
    return Response(BookingSerializer(booking).data)


# ------------------------------------------------------------------ stadion egasi

def managed_bookings(user):
    qs = Booking.objects.select_related('stadium', 'user')
    if user.is_admin:
        return qs
    return qs.filter(stadium__owner_telegram_id=user.telegram_id)


@api_view(['GET'])
@permission_classes([IsTelegramUser])
def owner_bookings(request):
    user = request.user
    if not user.is_admin and not Stadium.objects.filter(owner_telegram_id=user.telegram_id).exists():
        return error("Sizga biriktirilgan stadion yo'q.", status.HTTP_403_FORBIDDEN)

    scope = request.query_params.get('scope', 'pending')
    today = now_local().date()
    qs = managed_bookings(user)
    if scope == 'pending':
        qs = qs.filter(status=Booking.Status.PENDING, date__gte=today).order_by('date', 'start_hour')
    elif scope == 'upcoming':
        qs = qs.filter(status=Booking.Status.CONFIRMED, date__gte=today).order_by('date', 'start_hour')
    else:
        qs = qs.order_by('-created_at')
    stadium_id = request.query_params.get('stadium')
    if stadium_id and stadium_id.isdigit():
        qs = qs.filter(stadium_id=int(stadium_id))
    return Response(OwnerBookingSerializer(qs[:200], many=True).data)


@api_view(['POST'])
@permission_classes([IsTelegramUser])
def owner_booking_action(request, pk, action):
    new_status = {'confirm': Booking.Status.CONFIRMED, 'reject': Booking.Status.REJECTED,
                  'cancel': Booking.Status.CANCELLED}.get(action)
    if new_status is None:
        raise Http404
    booking = get_object_or_404(Booking.objects.select_related('stadium'), pk=pk)
    if not can_manage(request.user.telegram_id, booking):
        return error("Bu bronni boshqarishga ruxsatingiz yo'q.", status.HTTP_403_FORBIDDEN)
    try:
        booking = change_status(booking.pk, new_status, by='owner')
    except BookingError as exc:
        return error(exc.message, status.HTTP_409_CONFLICT)
    return Response(OwnerBookingSerializer(booking).data)


# ------------------------------------------------------------------ admin

def save_stadium(serializer, previous_owner=None):
    stadium = serializer.save()
    owner_notified = None
    if stadium.owner_telegram_id and stadium.owner_telegram_id != previous_owner:
        owner_notified = notifications.owner_linked(stadium)
    data = AdminStadiumSerializer(stadium_queryset().get(pk=stadium.pk)).data
    data['owner_notified'] = owner_notified
    return data


@api_view(['GET', 'POST'])
@permission_classes([IsPlatformAdmin])
def admin_stadiums(request):
    if request.method == 'GET':
        return Response(AdminStadiumSerializer(stadium_queryset(), many=True).data)
    serializer = AdminStadiumSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    return Response(save_stadium(serializer), status=status.HTTP_201_CREATED)


@api_view(['GET', 'PATCH', 'DELETE'])
@permission_classes([IsPlatformAdmin])
def admin_stadium_detail(request, pk):
    stadium = get_object_or_404(stadium_queryset(), pk=pk)
    if request.method == 'GET':
        return Response(AdminStadiumSerializer(stadium).data)
    if request.method == 'DELETE':
        stadium.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    previous_owner = stadium.owner_telegram_id
    serializer = AdminStadiumSerializer(stadium, data=request.data, partial=True)
    serializer.is_valid(raise_exception=True)
    return Response(save_stadium(serializer, previous_owner))


@api_view(['POST'])
@permission_classes([IsPlatformAdmin])
def admin_stadium_invite(request, pk):
    """Egani ulash uchun bir martalik taklif havolasi (yangisi eskisini bekor qiladi)."""
    stadium = get_object_or_404(Stadium, pk=pk)
    username = tg.bot_username()
    if not username:
        return error("Bot nomini aniqlab bo'lmadi. BOT_TOKEN to'g'riligini tekshiring.", status.HTTP_503_SERVICE_UNAVAILABLE)
    stadium.owner_invite_token = secrets.token_urlsafe(12)
    stadium.save(update_fields=['owner_invite_token', 'updated_at'])
    return Response({'link': f'https://t.me/{username}?start=own_{stadium.owner_invite_token}'})


@api_view(['POST'])
@permission_classes([IsPlatformAdmin])
@parser_classes([MultiPartParser, FormParser])
def admin_stadium_photos(request, pk):
    stadium = get_object_or_404(Stadium, pk=pk)
    files = request.FILES.getlist('images')
    if not files:
        return error('Rasm tanlanmagan.')
    try:
        processed = [process_upload(f) for f in files]
    except InvalidImage as exc:
        return error(str(exc))
    with transaction.atomic():
        order = (stadium.photos.aggregate(m=Max('sort_order'))['m'] or 0) + 1
        for index, (data, width, height) in enumerate(processed):
            StadiumPhoto.objects.create(stadium=stadium, data=data, width=width, height=height, sort_order=order + index)
    return Response(AdminStadiumSerializer(stadium_queryset().get(pk=pk)).data, status=status.HTTP_201_CREATED)


@api_view(['DELETE'])
@permission_classes([IsPlatformAdmin])
def admin_photo_delete(request, pk):
    photo = get_object_or_404(StadiumPhoto.objects.defer('data'), pk=pk)
    stadium_id = photo.stadium_id
    photo.delete()
    return Response(AdminStadiumSerializer(stadium_queryset().get(pk=stadium_id)).data)


@api_view(['POST'])
@permission_classes([IsPlatformAdmin])
@parser_classes([JSONParser])
def admin_photo_cover(request, pk):
    """Rasmni birinchi (asosiy) qilib qo'yadi."""
    photo = get_object_or_404(StadiumPhoto.objects.defer('data'), pk=pk)
    others = StadiumPhoto.objects.filter(stadium_id=photo.stadium_id).exclude(pk=pk)
    lowest = others.aggregate(m=Min('sort_order'))['m']
    photo.sort_order = (lowest - 1) if lowest is not None else 0
    photo.save(update_fields=['sort_order'])
    return Response(AdminStadiumSerializer(stadium_queryset().get(pk=photo.stadium_id)).data)
