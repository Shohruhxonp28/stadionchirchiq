import hashlib
import hmac
import json
import time
from datetime import timedelta
from io import BytesIO
from unittest import mock
from urllib.parse import urlencode

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone
from PIL import Image

from .auth import InvalidInitData, validate_init_data
from .models import Booking, Stadium, StadiumPhoto, TelegramUser

TOKEN = '123456789:TEST_TOKEN_abcdefghijklmnopqrstuvwxyz'
ADMIN_ID, OWNER_ID, CUSTOMER_ID = 1001, 2002, 3003


def make_init_data(user: dict, token: str = TOKEN, auth_date: int | None = None) -> str:
    fields = {'auth_date': str(auth_date or int(time.time())), 'query_id': 'AAA', 'user': json.dumps(user)}
    check = '\n'.join(f'{k}={fields[k]}' for k in sorted(fields))
    secret = hmac.new(b'WebAppData', token.encode(), hashlib.sha256).digest()
    fields['hash'] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return urlencode(fields)


def auth(user_id: int, **extra) -> dict:
    return {'HTTP_AUTHORIZATION': 'tma ' + make_init_data({'id': user_id, 'first_name': f'U{user_id}', **extra})}


@override_settings(BOT_TOKEN=TOKEN, ADMIN_TELEGRAM_IDS=[ADMIN_ID], WEBAPP_URL='https://app.example.uz/')
class ApiTests(TestCase):
    def setUp(self):
        patcher = mock.patch('core.telegram_api.call', side_effect=self.fake_call)
        patcher.start()
        self.addCleanup(patcher.stop)
        # TestCase tranzaksiyasi commit qilinmaydi — on_commit callback'larini darhol bajaramiz
        commit_patcher = mock.patch('django.db.transaction.on_commit', side_effect=lambda func, *a, **k: func())
        commit_patcher.start()
        self.addCleanup(commit_patcher.stop)
        self.sent = []
        self.stadium = Stadium.objects.create(
            name='39-maktab stadioni', address="Shumanay 3-tor ko'chasi", price_per_hour=220000,
            open_hour=8, close_hour=24, phone='+998 95 889 05 23', owner_telegram_id=OWNER_ID,
        )
        self.tomorrow = (timezone.localtime() + timedelta(days=1)).date()

    def fake_call(self, method, **params):
        self.sent.append((method, params))
        if method == 'getMe':
            return {'id': 1, 'is_bot': True, 'username': 'stadion_test_bot'}
        return {'message_id': 77, 'chat': {'id': params.get('chat_id')}} if method == 'sendMessage' else True

    def messages_to(self, chat_id):
        return [p['text'] for m, p in self.sent if m == 'sendMessage' and p['chat_id'] == chat_id]

    def book(self, user_id=CUSTOMER_ID, start=18, end=20, day=None, use_bonus=False):
        return self.client.post('/api/bookings/', {
            'stadium_id': self.stadium.pk, 'date': (day or self.tomorrow).isoformat(),
            'start_hour': start, 'end_hour': end, 'customer_name': 'Ali', 'customer_phone': '+998 90 123 45 67',
            'use_bonus': use_bonus,
        }, content_type='application/json', **auth(user_id))

    # ---------------------------------------------------------------- auth
    def test_init_data_validation(self):
        user = validate_init_data(make_init_data({'id': 5, 'first_name': 'A'}), TOKEN, 3600)
        self.assertEqual(user['id'], 5)
        with self.assertRaises(InvalidInitData):
            validate_init_data(make_init_data({'id': 5}, token='999:other'), TOKEN, 3600)
        with self.assertRaises(InvalidInitData):
            validate_init_data(make_init_data({'id': 5}, auth_date=int(time.time()) - 7200), TOKEN, 3600)

    def test_me_requires_telegram(self):
        self.assertEqual(self.client.get('/api/me/').status_code, 401)
        bad = {'HTTP_AUTHORIZATION': 'tma ' + make_init_data({'id': 1}, token='999:x')}
        self.assertEqual(self.client.get('/api/me/', **bad).status_code, 401)
        response = self.client.get('/api/me/', **auth(OWNER_ID, username='owner'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['owned_stadiums'], [{'id': self.stadium.pk, 'name': self.stadium.name}])
        self.assertFalse(response.json()['is_admin'])
        self.assertTrue(self.client.get('/api/me/', **auth(ADMIN_ID)).json()['is_admin'])

    # ---------------------------------------------------------------- public
    def test_stadium_list_and_slots(self):
        hidden = Stadium.objects.create(name='Yopiq', address='x', price_per_hour=1, phone='+998901234567', is_active=False)
        data = self.client.get('/api/stadiums/').json()
        self.assertEqual([s['id'] for s in data], [self.stadium.pk])
        self.assertNotIn('owner_telegram_id', data[0])
        self.assertEqual(self.client.get(f'/api/stadiums/{hidden.pk}/').status_code, 404)

        slots = self.client.get(f'/api/stadiums/{self.stadium.pk}/slots/?date={self.tomorrow}').json()['slots']
        self.assertEqual(len(slots), 16)
        self.assertTrue(all(s['status'] == 'free' for s in slots))
        far = (timezone.localtime() + timedelta(days=60)).date()
        self.assertEqual(self.client.get(f'/api/stadiums/{self.stadium.pk}/slots/?date={far}').status_code, 400)

    # ---------------------------------------------------------------- booking flow
    def test_booking_flow_owner_confirms_via_bot(self):
        response = self.book()
        self.assertEqual(response.status_code, 201, response.content)
        booking = Booking.objects.get()
        self.assertEqual(booking.total_price, 440000)
        self.assertEqual(booking.status, 'pending')

        # Egaga tasdiqlash tugmalari bilan xabar, mijozga "yuborildi" xabari
        owner_msg = [p for m, p in self.sent if m == 'sendMessage' and p['chat_id'] == OWNER_ID][0]
        self.assertIn('18:00–20:00', owner_msg['text'])
        self.assertIn('440 000', owner_msg['text'])
        buttons = owner_msg['reply_markup']['inline_keyboard'][0]
        self.assertEqual([b['callback_data'] for b in buttons], [f'bk:ok:{booking.pk}', f'bk:no:{booking.pk}'])
        self.assertTrue(self.messages_to(CUSTOMER_ID))
        booking.refresh_from_db()
        self.assertEqual(booking.owner_message_id, 77)

        # Vaqt band ko'rinadi va qayta bron qilib bo'lmaydi
        slots = {s['hour']: s['status'] for s in self.client.get(f'/api/stadiums/{self.stadium.pk}/slots/?date={self.tomorrow}').json()['slots']}
        self.assertEqual((slots[17], slots[18], slots[19], slots[20]), ('free', 'pending', 'pending', 'free'))
        self.assertEqual(self.book(user_id=4004, start=19, end=21).status_code, 409)

        # Begona odam tugmani bossa — ruxsat yo'q
        self.sent.clear()
        self.post_webhook({'update_id': 1, 'callback_query': {'id': 'c1', 'data': f'bk:ok:{booking.pk}', 'from': {'id': 4004}}})
        booking.refresh_from_db()
        self.assertEqual(booking.status, 'pending')

        # Ega bot orqali tasdiqlaydi
        self.sent.clear()
        self.post_webhook({'update_id': 2, 'callback_query': {'id': 'c2', 'data': f'bk:ok:{booking.pk}', 'from': {'id': OWNER_ID}}})
        booking.refresh_from_db()
        self.assertEqual(booking.status, 'confirmed')
        self.assertIn('tasdiqlandi', self.messages_to(CUSTOMER_ID)[0])
        self.assertIn('editMessageText', [m for m, _ in self.sent])
        slots = {s['hour']: s['status'] for s in self.client.get(f'/api/stadiums/{self.stadium.pk}/slots/?date={self.tomorrow}').json()['slots']}
        self.assertEqual(slots[18], 'booked')

        # Ikkinchi marta bosish — xato xabari
        self.post_webhook({'update_id': 3, 'callback_query': {'id': 'c3', 'data': f'bk:ok:{booking.pk}', 'from': {'id': OWNER_ID}}})
        booking.refresh_from_db()
        self.assertEqual(booking.status, 'confirmed')

    def test_customer_cancel_frees_slot_and_notifies_owner(self):
        booking_id = self.book().json()['id']
        mine = self.client.get('/api/bookings/', **auth(CUSTOMER_ID)).json()
        self.assertEqual(mine[0]['id'], booking_id)
        self.assertTrue(mine[0]['can_cancel'])
        self.assertEqual(self.client.post(f'/api/bookings/{booking_id}/cancel/', **auth(4004)).status_code, 404)
        self.sent.clear()
        response = self.client.post(f'/api/bookings/{booking_id}/cancel/', **auth(CUSTOMER_ID))
        self.assertEqual(response.json()['status'], 'cancelled')
        self.assertTrue(any('bekor qildi' in t for t in self.messages_to(OWNER_ID)))
        self.assertEqual(self.book(user_id=4004).status_code, 201)

    def test_booking_validation(self):
        self.assertEqual(self.book(start=6, end=8).status_code, 409)       # ish vaqtidan tashqari
        self.assertEqual(self.book(start=10, end=20).status_code, 409)     # 6 soatdan ko'p
        yesterday = (timezone.localtime() - timedelta(days=1)).date()
        self.assertEqual(self.book(day=yesterday).status_code, 409)
        bad_phone = self.client.post('/api/bookings/', {
            'stadium_id': self.stadium.pk, 'date': self.tomorrow.isoformat(), 'start_hour': 10, 'end_hour': 11,
            'customer_name': 'A', 'customer_phone': 'abc',
        }, content_type='application/json', **auth(CUSTOMER_ID))
        self.assertEqual(bad_phone.status_code, 400)

    def test_owner_panel(self):
        booking_id = self.book().json()['id']
        self.assertEqual(self.client.get('/api/owner/bookings/', **auth(CUSTOMER_ID)).status_code, 403)
        pending = self.client.get('/api/owner/bookings/?scope=pending', **auth(OWNER_ID)).json()
        self.assertEqual(pending[0]['customer_phone'], '+998 90 123 45 67')
        self.assertEqual(self.client.post(f'/api/owner/bookings/{booking_id}/confirm/', **auth(CUSTOMER_ID)).status_code, 403)
        response = self.client.post(f'/api/owner/bookings/{booking_id}/reject/', **auth(OWNER_ID))
        self.assertEqual(response.json()['status'], 'rejected')
        self.assertIn('rad etildi', self.messages_to(CUSTOMER_ID)[-1])

    def test_no_owner_sends_to_admins(self):
        self.stadium.owner_telegram_id = None
        self.stadium.save()
        self.book()
        self.assertTrue(self.messages_to(ADMIN_ID))

    # ---------------------------------------------------------------- admin
    def test_admin_crud_and_owner_link(self):
        payload = {
            'name': 'Chilonzor 182-maktab', 'address': "Qatortol 1-ko'chasi", 'price_per_hour': 200000,
            'open_hour': 7, 'close_hour': 23, 'phone': '+998958890523', 'size': '6x6', 'roof': 'covered',
            'surface': 'artificial', 'latitude': '41.285', 'longitude': '69.204', 'owner_telegram_id': 5005,
        }
        self.assertEqual(self.client.post('/api/admin/stadiums/', payload, content_type='application/json', **auth(OWNER_ID)).status_code, 403)
        response = self.client.post('/api/admin/stadiums/', payload, content_type='application/json', **auth(ADMIN_ID))
        self.assertEqual(response.status_code, 201, response.content)
        stadium_id = response.json()['id']
        self.assertTrue(response.json()['owner_notified'])
        self.assertTrue(any('ega sifatida biriktirildingiz' in t for t in self.messages_to(5005)))

        bad = self.client.patch(f'/api/admin/stadiums/{stadium_id}/', {'close_hour': 5}, content_type='application/json', **auth(ADMIN_ID))
        self.assertEqual(bad.status_code, 400)

        # Rasm yuklash, asosiy qilish, o'chirish
        def image(name):
            buffer = BytesIO()
            Image.new('RGB', (3000, 2000), 'green').save(buffer, 'PNG')
            return SimpleUploadedFile(name, buffer.getvalue(), content_type='image/png')
        response = self.client.post(f'/api/admin/stadiums/{stadium_id}/photos/', {'images': [image('a.png'), image('b.png')]}, **auth(ADMIN_ID))
        self.assertEqual(response.status_code, 201, response.content)
        photos = response.json()['photos']
        self.assertEqual(len(photos), 2)
        self.assertEqual(photos[0]['width'], 1600)
        image_response = self.client.get(photos[0]['url'])
        self.assertEqual(image_response['Content-Type'], 'image/jpeg')
        not_image = SimpleUploadedFile('x.png', b'not an image')
        self.assertEqual(self.client.post(f'/api/admin/stadiums/{stadium_id}/photos/', {'images': [not_image]}, **auth(ADMIN_ID)).status_code, 400)
        response = self.client.post(f"/api/admin/photos/{photos[1]['id']}/cover/", **auth(ADMIN_ID))
        self.assertEqual(response.json()['photos'][0]['id'], photos[1]['id'])
        self.client.delete(f"/api/admin/photos/{photos[0]['id']}/", **auth(ADMIN_ID))
        self.assertEqual(StadiumPhoto.objects.count(), 1)

        self.assertEqual(self.client.delete(f'/api/admin/stadiums/{stadium_id}/', **auth(ADMIN_ID)).status_code, 204)

    # ---------------------------------------------------------------- bot
    def post_webhook(self, update, secret=None):
        from config.telegram import webhook_secret
        return self.client.post('/telegram/webhook/', json.dumps(update), content_type='application/json',
                                HTTP_X_TELEGRAM_BOT_API_SECRET_TOKEN=secret or webhook_secret())

    def test_bot_start(self):
        self.assertEqual(self.post_webhook({'update_id': 1}, secret='wrong').status_code, 403)
        message = {'message_id': 1, 'date': 0, 'chat': {'id': OWNER_ID, 'type': 'private'},
                   'from': {'id': OWNER_ID, 'first_name': 'Ega <b>', 'language_code': 'ru'}, 'text': '/start'}
        self.assertEqual(self.post_webhook({'update_id': 1, 'message': message}).status_code, 200)
        text = self.messages_to(OWNER_ID)[0]
        self.assertIn('Ega &lt;b&gt;', text)
        self.assertIn('владелец', text)
        markup = [p for m, p in self.sent if m == 'sendMessage'][0]['reply_markup']
        self.assertEqual(markup['inline_keyboard'][0][0]['web_app']['url'], 'https://app.example.uz/')
        self.assertEqual(TelegramUser.objects.get(telegram_id=OWNER_ID).language, 'ru')


    def test_owner_invite_link(self):
        other = Stadium.objects.create(name='Yangi arena', address='x', price_per_hour=100000, phone='+998901234567')
        self.assertEqual(self.client.post(f'/api/admin/stadiums/{other.pk}/invite/', **auth(OWNER_ID)).status_code, 403)
        link = self.client.post(f'/api/admin/stadiums/{other.pk}/invite/', **auth(ADMIN_ID)).json()['link']
        self.assertTrue(link.startswith('https://t.me/stadion_test_bot?start=own_'))
        payload = link.split('start=')[1]

        message = {'message_id': 1, 'date': 0, 'chat': {'id': 5005, 'type': 'private'},
                   'from': {'id': 5005, 'first_name': 'Sardor', 'username': 'sardor'}, 'text': f'/start {payload}'}
        self.post_webhook({'update_id': 1, 'message': message})
        other.refresh_from_db()
        self.assertEqual((other.owner_telegram_id, other.owner_name, other.owner_invite_token), (5005, 'Sardor', ''))
        self.assertTrue(any('ega sifatida biriktirildingiz' in t for t in self.messages_to(5005)))
        self.assertTrue(any('Sardor' in t and 'Yangi arena' in t for t in self.messages_to(ADMIN_ID)))

        # Havola bir martalik
        message['from'] = {'id': 6006, 'first_name': 'Begona'}
        message['chat'] = {'id': 6006, 'type': 'private'}
        self.post_webhook({'update_id': 2, 'message': message})
        other.refresh_from_db()
        self.assertEqual(other.owner_telegram_id, 5005)
        self.assertIn('eskirgan', self.messages_to(6006)[-1])

    # ---------------------------------------------------------------- bonus
    def test_bonus_earn_spend_refund(self):
        # 1-bron: 2 soat × 220 000 = 440 000, Bronza 3% → 13 200 bonus
        self.book()
        first = Booking.objects.get()
        self.client.post(f'/api/owner/bookings/{first.pk}/confirm/', **auth(OWNER_ID))
        first.refresh_from_db()
        self.assertEqual(first.bonus_earned, 13200)
        self.assertIn('+13 200', self.messages_to(CUSTOMER_ID)[-1])
        summary = self.client.get('/api/bonus/', **auth(CUSTOMER_ID)).json()
        self.assertEqual(summary['balance'], 13200)
        self.assertEqual(summary['hours_played'], 2)
        self.assertEqual(summary['level']['code'], 'bronze')
        self.assertEqual(summary['next_level']['hours_left'], 8)
        self.assertEqual(summary['history'][0]['amount'], 13200)

        # 2-bron bonus bilan: butun balans ishlatiladi (narxning 50% dan kam)
        response = self.book(start=10, end=11, use_bonus=True)
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response.json()['bonus_used'], 13200)
        self.assertEqual(response.json()['payable'], 220000 - 13200)
        self.assertEqual(TelegramUser.objects.get(telegram_id=CUSTOMER_ID).bonus_balance, 0)
        owner_msg = self.messages_to(OWNER_ID)[-1]
        self.assertIn("Mijoz to'laydi: 206 800", owner_msg)

        # Ega rad etsa — bonus qaytadi
        second = Booking.objects.get(start_hour=10)
        self.client.post(f'/api/owner/bookings/{second.pk}/reject/', **auth(OWNER_ID))
        self.assertEqual(TelegramUser.objects.get(telegram_id=CUSTOMER_ID).bonus_balance, 13200)

        # Tasdiqlangan bron bekor qilinsa — yig'ilgan bonus qaytarib olinadi
        self.client.post(f'/api/owner/bookings/{first.pk}/cancel/', **auth(OWNER_ID))
        self.assertEqual(TelegramUser.objects.get(telegram_id=CUSTOMER_ID).bonus_balance, 0)
        kinds = list(TelegramUser.objects.get(telegram_id=CUSTOMER_ID).bonus_transactions.values_list('kind', flat=True))
        self.assertEqual(kinds, ['revoke', 'refund', 'spend', 'earn'])

    def test_bonus_redeem_capped_at_half_price(self):
        user = TelegramUser.objects.create(telegram_id=CUSTOMER_ID, first_name='Ali', bonus_balance=500000)
        response = self.book(start=10, end=11, use_bonus=True)
        self.assertEqual(response.json()['bonus_used'], 110000)
        user.refresh_from_db()
        self.assertEqual(user.bonus_balance, 390000)
        # Me javobida balans ko'rinadi
        me = self.client.get('/api/me/', **auth(CUSTOMER_ID)).json()
        self.assertEqual((me['bonus_balance'], me['bonus_max_redeem_percent']), (390000, 50))
