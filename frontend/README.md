# Stadion Chirchiq — Mini App frontend

React 19 + TypeScript + Vite + Tailwind. Telegram Mini App sifatida ishlaydi.

- `npm run dev` — dev server (http://localhost:5173), `/api` so'rovlari `127.0.0.1:8000` ga proksi qilinadi.
  Telegram'siz sinash uchun `frontend/.env.local` ga `VITE_DEV_USER_ID=<telegram id>` yozing (backend `DEBUG=True` bo'lishi kerak).
- `npm run build` — build `../backend/webapp/` ga yoziladi; Django uni `/` manzilda xizmat qiladi. Build natijasini commit qiling.
- `npm run lint` — oxlint.

Tuzilma: `src/lib` (API, i18n uz/ru, Telegram SDK, formatlash), `src/components` (layout, UI), `src/pages` (sahifalar).
