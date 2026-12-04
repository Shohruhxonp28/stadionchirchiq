import { useState, useEffect, type FC } from 'react';
import { MapPin, Trophy, ShieldCheck, Globe, Calendar } from 'lucide-react';

declare global {
  interface Window {
    Telegram?: {
      WebApp?: {
        ready: () => void;
        expand: () => void;
        close: () => void;
        initData: string;
        initDataUnsafe?: {
          user?: {
            id: number;
            first_name: string;
            last_name?: string;
            username?: string;
            language_code?: string;
          };
        };
        themeParams?: Record<string, string>;
        colorScheme?: 'light' | 'dark';
      };
    };
  }
}

type Lang = 'uz' | 'ru';

// Telegram SDK index.html'da sinxron yuklanadi, shuning uchun ma'lumot render paytida tayyor.
const telegramUser = window.Telegram?.WebApp?.initDataUnsafe?.user;

export const App: FC = () => {
  const [lang, setLang] = useState<Lang>(() =>
    telegramUser?.language_code === 'ru' ? 'ru' : 'uz'
  );
  const tgUser = telegramUser?.first_name ?? null;

  useEffect(() => {
    const tg = window.Telegram?.WebApp;
    if (!tg) return;
    tg.ready();
    tg.expand();
  }, []);

  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);

  const content = {
    uz: {
      badge: "Chirchiq & Multi-City Platformasi",
      title: "Stadion Chirchiq",
      subtitle: "Futbol maydonlarini bron qilish platformasi",
      welcome: tgUser ? `Xush kelibsiz, ${tgUser}!` : "Xush kelibsiz!",
      cityLabel: "Faol Shahar",
      city: "Chirchiq shahri",
      phase: "1-Bosqich: Loyiha Asosi va Texnologik Stack Muvaffaqiyatli O'rnatildi",
      specs: [
        { label: "Backend", desc: "Django 5.1 + REST Framework + Celery" },
        { label: "Ma'lumotlar Bazasi", desc: "PostgreSQL / SQLite Multi-City arxitekturasi" },
        { label: "Bot", desc: "aiogram 3.x Telegram Bot SDK" },
        { label: "Frontend", desc: "React 19 + TypeScript + Vite + Tailwind CSS" },
        { label: "To'lovlar", desc: "Click & Payme integratsiyasiga tayyor" },
      ],
      nextStep: "Keyingi qadam: 2-Bosqich (Foydalanuvchilar va Telegram initData autentifikatsiyasi)"
    },
    ru: {
      badge: "Платформа Чирчик & Мульти-Город",
      title: "Стадион Чирчик",
      subtitle: "Платформа бронирования футбольных стадионов",
      welcome: tgUser ? `Добро пожаловать, ${tgUser}!` : "Добро пожаловать!",
      cityLabel: "Активный Город",
      city: "город Чирчик",
      phase: "Фаза 1: Основа Проекта и Технологический Стек Успешно Настроены",
      specs: [
        { label: "Бэкенд", desc: "Django 5.1 + REST Framework + Celery" },
        { label: "База Данных", desc: "PostgreSQL / SQLite Архитектура Мульти-Город" },
        { label: "Бот", desc: "aiogram 3.x Telegram Bot SDK" },
        { label: "Фронтенд", desc: "React 19 + TypeScript + Vite + Tailwind CSS" },
        { label: "Платежи", desc: "Готовность к интеграции Click & Payme" },
      ],
      nextStep: "Следующий шаг: Фаза 2 (Пользователи и Telegram initData аутентификация)"
    }
  };

  const t = content[lang];

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col items-center p-4 max-w-md mx-auto select-none">
      {/* Top Bar with Language Switcher */}
      <div className="w-full flex items-center justify-between py-3 border-b border-slate-800/80 mb-6">
        <div className="flex items-center gap-2 text-emerald-400 font-semibold text-sm">
          <Trophy className="w-5 h-5 text-emerald-400" />
          <span>STADION CHIRCHIQ</span>
        </div>

        <div className="flex items-center bg-slate-900 border border-slate-800 rounded-full p-1 text-xs">
          <button
            type="button"
            aria-pressed={lang === 'uz'}
            onClick={() => setLang('uz')}
            className={`px-3 py-1 rounded-full transition-all duration-200 ${
              lang === 'uz' ? 'bg-emerald-600 text-white font-medium shadow' : 'text-slate-400 hover:text-white'
            }`}
          >
            UZ
          </button>
          <button
            type="button"
            aria-pressed={lang === 'ru'}
            onClick={() => setLang('ru')}
            className={`px-3 py-1 rounded-full transition-all duration-200 ${
              lang === 'ru' ? 'bg-emerald-600 text-white font-medium shadow' : 'text-slate-400 hover:text-white'
            }`}
          >
            RU
          </button>
        </div>
      </div>

      {/* Hero Badge */}
      <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-xs font-medium mb-4">
        <Globe className="w-3.5 h-3.5" />
        <span>{t.badge}</span>
      </div>

      {/* Title & Welcome */}
      <h1 className="text-2xl font-bold text-center tracking-tight text-white mb-1">
        {t.title}
      </h1>
      <p className="text-xs text-slate-400 text-center mb-2">
        {t.subtitle}
      </p>
      <p className="text-sm font-medium text-emerald-400 text-center mb-6">
        {t.welcome}
      </p>

      {/* Active City Card */}
      <div className="w-full bg-slate-900/90 border border-slate-800 rounded-2xl p-4 mb-4 shadow-lg backdrop-blur-sm">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400">
              <MapPin className="w-5 h-5" />
            </div>
            <div>
              <span className="text-xs text-slate-400 block">{t.cityLabel}</span>
              <span className="text-base font-bold text-white">{t.city}</span>
            </div>
          </div>
          <span className="text-xs px-2.5 py-1 rounded-full bg-emerald-500/20 text-emerald-300 font-medium">
            Active MVP
          </span>
        </div>
      </div>

      {/* Phase 1 Status Box */}
      <div className="w-full bg-slate-900/60 border border-slate-800/80 rounded-2xl p-4 mb-5">
        <div className="flex items-center gap-2 text-xs font-semibold text-emerald-400 mb-3 uppercase tracking-wider">
          <ShieldCheck className="w-4 h-4" />
          <span>{t.phase}</span>
        </div>

        <div className="space-y-2.5">
          {t.specs.map((item, idx) => (
            <div key={idx} className="flex items-center justify-between text-xs py-1 border-b border-slate-800/50 last:border-0">
              <span className="text-slate-400 font-medium">{item.label}:</span>
              <span className="text-slate-200 text-right">{item.desc}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Next Step Info */}
      <div className="w-full bg-emerald-950/40 border border-emerald-800/40 rounded-xl p-3.5 text-center text-xs text-emerald-300">
        <Calendar className="w-4 h-4 inline-block mr-1.5 mb-0.5 text-emerald-400" />
        <span>{t.nextStep}</span>
      </div>

      <div className="mt-auto pt-6 text-[10px] text-slate-500 text-center">
        Stadion Chirchiq Mini App v1.0.0 (Phase 1 Setup Verified)
      </div>
    </div>
  );
};

export default App;
