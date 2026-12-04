# Stadion Chirchiq — Telegram Mini App (frontend)

React 19 + TypeScript + Vite + Tailwind CSS.

```bash
npm install
npm run dev      # http://localhost:5173 (/api so'rovlari 127.0.0.1:8000 ga proxy qilinadi)
npm run build    # tsc + production build -> dist/
npm run lint     # oxlint
```

Telegram ichida ochish uchun Mini App **HTTPS** manzilda bo'lishi kerak
(masalan, ngrok tunnel). O'sha manzilni ildizdagi `.env` faylida `WEBAPP_URL` ga yozing.
