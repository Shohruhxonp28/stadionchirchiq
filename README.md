# 🏟 Stadion Chirchiq - Telegram Mini App & Sports Field Booking Platform

A production-ready platform for booking football stadiums and sports fields, starting in **Chirchiq, Uzbekistan** with full multi-city architecture (ready for Tashkent, Olmaliq, Angren, and others).

---

## 🛠 Technology Stack

- **Backend**: Python 3.14+, Django 5.1, Django REST Framework, Celery, Redis
- **Database**: PostgreSQL (or SQLite for local development via `DB_ENGINE`)
- **Telegram Bot**: Python, aiogram 3.x
- **Frontend / Mini App**: React 19, TypeScript, Vite, Tailwind CSS, Lucide Icons
- **Payments**: Click & Payme Merchant API integrations
- **Localization**: Bilingual (🇺🇿 Uzbek & 🇷🇺 Russian)

---

## 📁 Project Structure

```text
statdionchirchiq/
├── .env.example          # Environment variable template
├── .env                  # Local environment configuration
├── .gitignore            # Git exclusion rules
├── README.md             # Project documentation
│
├── backend/              # Django REST Framework backend
│   ├── config/           # Django project settings, URLs, Celery
│   │   ├── settings.py   # Configured for DRF, CORS, multi-city DB
│   │   ├── urls.py       # Root API URLs & health check
│   │   ├── celery.py     # Celery worker configuration
│   │   └── wsgi.py
│   ├── apps/             # Domain modular apps (users, stadiums, bookings, etc.)
│   ├── manage.py
│   └── requirements.txt
│
├── bot/                  # aiogram 3.x Telegram Bot
│   ├── handlers/         # Message & callback handlers (/start, language, etc.)
│   ├── keyboards/        # Inline & reply keyboards (WebApp buttons, language)
│   ├── config.py         # Bot environment loader
│   ├── main.py           # Bot runner entrypoint
│   └── requirements.txt
│
└── frontend/             # React + TypeScript Telegram Mini App
    ├── src/
    │   ├── App.tsx       # Mini App root component with Telegram WebApp SDK
    │   ├── index.css     # Tailwind CSS & Telegram theme styling
    │   └── main.tsx
    ├── index.html        # Telegram WebApp JS script & mobile viewport
    ├── tailwind.config.js
    └── package.json
```

---

## 🚀 Getting Started

### 1. Python Virtual Environment Setup

Create the virtual environment at `./venv` (a venv copied from another computer
will not work — recreate it if `python.exe` cannot be found):

```powershell
py -m venv venv
```

To activate:

- **Windows (PowerShell)**:
  ```powershell
  .\venv\Scripts\Activate.ps1
  ```
- **Linux/macOS**:
  ```bash
  source venv/bin/activate
  ```

Dependencies are installed via:
```bash
pip install -r backend/requirements.txt -r bot/requirements.txt
```

---

### 2. Environment Configuration

Copy `.env.example` to `.env` and fill in your credentials:
```bash
cp .env.example .env
```

Key variables:
- `BOT_TOKEN`: Telegram Bot token obtained from [@BotFather](https://t.me/BotFather)
- `WEBAPP_URL`: **HTTPS** URL of the frontend (e.g. an ngrok tunnel to `localhost:5173`). Telegram rejects `http://` WebApp buttons, so with a non-HTTPS URL the bot hides the Mini App button.
- `DB_ENGINE`: `django.db.backends.sqlite3` (no server needed) or `django.db.backends.postgresql` (needs a running PostgreSQL; there is no automatic fallback)
- `SECRET_KEY`: required when `DEBUG=False` — the backend refuses to start with a placeholder key

---

### 3. Running the Django Backend

```powershell
.\venv\Scripts\python.exe backend\manage.py migrate
.\venv\Scripts\python.exe backend\manage.py runserver 8000
```
API Health Check: [http://127.0.0.1:8000/api/health/](http://127.0.0.1:8000/api/health/)

---

### 4. Running the Telegram Bot

```powershell
.\venv\Scripts\python.exe bot\main.py
```

---

### 5. Running the React Mini App (Frontend)

```bash
cd frontend
npm install
npm run dev
```
Open [http://localhost:5173](http://localhost:5173) in your browser or through the Telegram WebApp test client.
