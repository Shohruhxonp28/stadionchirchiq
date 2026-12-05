# 🏟 Stadion Chirchiq — Telegram Mini App

Chirchiqdagi futbol maydonlarini Telegram bot ichidagi Mini App orqali band qilish platformasi.

- **Mijoz** maydonlarni ko'radi (rasmlar, narx, ish vaqti, o'lcham, tom, chim turi, xarita, telefonlar), bo'sh/band soatlarni ko'rib bron so'rovini yuboradi.
- **Stadion egasi** so'rovni bot xabarida bitta tugma bilan tasdiqlaydi yoki rad etadi (yoki ilovadagi "Bron so'rovlari" bo'limida).
- **Admin** ilovadagi Admin panelda stadionlarni qo'shadi va egasini Telegram ID orqali biriktiradi.
- **Bonus tizimi**: tasdiqlangan har bir brondan to'lovning bir qismi keshbek bo'lib qaytadi va keyingi bronlarda ishlatiladi.

## Arxitektura

Bitta Render Web Service hammasini bajaradi:

| Yo'l | Vazifasi |
|---|---|
| `/` | React Mini App (build `backend/webapp/` ichida, Django xizmat qiladi) |
| `/api/...` | Django REST API (Telegram `initData` imzosi bilan autentifikatsiya) |
| `/telegram/webhook/` | Telegram bot webhook (gunicorn ishga tushganda avtomatik ro'yxatdan o'tadi) |
| `/admin/` | Django admin (zaxira boshqaruv, qo'lda bonus berish) |

```text
backend/
  config/            # settings, urls, wsgi, telegram webhook
  apps/core/         # modellar, API, bot, bildirishnomalar, bonus tizimi, testlar
  webapp/            # frontend build (npm run build natijasi — git'da saqlanadi)
frontend/            # React 19 + TypeScript + Vite + Tailwind
```

## Bonus tizimi

| Daraja | O'ynalgan soat | Keshbek |
|---|---|---|
| Bronza | 0+ | 3% |
| Kumush | 10+ | 5% |
| Oltin | 30+ | 7% |
| Platina | 60+ | 10% |

- Bron tasdiqlanganda mijoz to'lagan summaning daraja foizi bonus balansiga tushadi.
- Keyingi bronda bonus bilan narxning `BONUS_MAX_REDEEM_PERCENT` (standart 50%) foizigacha to'lash mumkin. Egaga kelgan xabarda chegirma va mijoz to'laydigan summa ko'rsatiladi.
- Bron rad etilsa yoki bekor qilinsa — ishlatilgan bonus qaytadi, tasdiqlangan bron bekor bo'lsa yig'ilgan bonus qaytarib olinadi.
- Admin Django admin → "Bonus amallari" orqali qo'lda bonus qo'shishi/ayirishi mumkin.

## Render'ga chiqarish

1. **Web Service** sozlamalari:
   - Root Directory: `backend`
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `gunicorn config.wsgi`
2. **Environment** (`.env.example` ga qarang): `SECRET_KEY`, `BOT_TOKEN`, `ADMIN_TELEGRAM_IDS`, `DATABASE_URL`.
3. **PostgreSQL**: Render'da PostgreSQL yarating va `DATABASE_URL` ga ulang — aks holda har deployda ma'lumotlar o'chadi.
4. Server ishga tushganda migratsiyalar va static fayllar avtomatik bajariladi (`AUTO_MIGRATE=False` bilan o'chiriladi), bot esa avtomatik sozlanadi: webhook, menyu tugmasi ("Ochish") va buyruqlar.

## Admin uchun qo'llanma

1. Botga `/start` bosing → **Ochish** → **Profil** → **Admin panel**.
2. **Yangi stadion qo'shish**: nomi, manzil, narx, ish vaqti, o'lcham, tom, chim turi, telefonlar, xaritadagi joylashuv (koordinata yoki Yandex/Google havolasi), rasmlar.
3. **Egasini biriktirish**: stadion sahifasida **Taklif havolasini olish** → **Yuborish** (yoki nusxalab egaga jo'nating). Ega havolani bosib botni ochishi bilan stadionga avtomatik biriktiriladi, sizga xabar keladi va bron so'rovlari unga kela boshlaydi. Havola bir martalik. Ega biriktirilmagan bo'lsa so'rovlar adminlarga keladi.

## Lokal ishga tushirish

```powershell
python -m venv venv; venv\Scripts\pip install -r backend\requirements.txt
copy .env.example backend\.env      # DEBUG=True qoldiring
venv\Scripts\python backend\manage.py migrate
venv\Scripts\python backend\manage.py runserver
```

Frontend (alohida oynada): `frontend/.env.local` ga `VITE_DEV_USER_ID=<sizning ID>` yozing (DEBUG rejimida Telegram'siz sinash uchun), keyin:

```powershell
cd frontend; npm install; npm run dev
```

O'zgarishlardan keyin `npm run build` — natija `backend/webapp/` ga yoziladi va commit qilinadi.

Testlar: `venv\Scripts\python backend\manage.py test core`
