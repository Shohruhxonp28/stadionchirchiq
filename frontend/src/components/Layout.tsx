import { CalendarDays, ChevronLeft, Gift, House, Moon, Sun, User } from 'lucide-react'
import type { ReactNode } from 'react'
import { useApp, type Tab } from '../lib/app'
import { haptic, telegramUser } from '../lib/telegram'

export function Logo({ className = 'h-11 w-11' }: { className?: string }) {
  return (
    <div className={`${className} shrink-0 overflow-hidden rounded-2xl bg-gradient-to-br from-emerald-600 to-emerald-900 p-1.5 shadow-lg`}>
      <svg viewBox="0 0 40 40" className="h-full w-full" fill="none" stroke="white" strokeWidth="1.8">
        <rect x="3" y="7" width="34" height="26" rx="3" strokeOpacity="0.9" />
        <line x1="20" y1="7" x2="20" y2="33" strokeOpacity="0.9" />
        <circle cx="20" cy="20" r="5" strokeOpacity="0.9" />
        <rect x="3" y="14" width="6" height="12" strokeOpacity="0.9" />
        <rect x="31" y="14" width="6" height="12" strokeOpacity="0.9" />
        <circle cx="33" cy="6" r="3.2" fill="#facc15" stroke="none" />
      </svg>
    </div>
  )
}

export function Header() {
  const { lang, setLang, theme, toggleTheme, me, switchTab, canGoBack, back } = useApp()
  const initial = (me?.first_name || telegramUser?.first_name || 'S').charAt(0).toUpperCase()

  return (
    <header className="sticky top-0 z-30 border-b border-line/[0.07] bg-bg/90 backdrop-blur-xl">
      <div className="mx-auto flex max-w-xl items-center justify-between gap-3 px-4 py-3">
        <div className="flex min-w-0 items-center gap-2.5">
          {canGoBack && (
            <button onClick={back} className="-ml-1 grid h-9 w-9 place-items-center rounded-full bg-surface2" aria-label="Orqaga">
              <ChevronLeft className="h-5 w-5" />
            </button>
          )}
          <button onClick={() => switchTab('home')} className="flex min-w-0 items-center gap-2.5">
            <Logo className={canGoBack ? 'hidden h-11 w-11 min-[400px]:block' : 'h-11 w-11'} />
            <span className="flex min-w-0 flex-col text-left leading-none">
              <span className="truncate text-lg font-extrabold tracking-tight">Stadion</span>
              <span className="truncate text-sm font-bold text-muted">Chirchiq</span>
            </span>
          </button>
        </div>

        <div className="flex items-center gap-2">
          <div className="flex items-center rounded-2xl border border-line/10 bg-surface p-1">
            {(['uz', 'ru'] as const).map((code) => (
              <button
                key={code}
                onClick={() => {
                  haptic.select()
                  setLang(code)
                }}
                className={`rounded-xl px-3 py-1.5 text-xs font-bold transition ${
                  lang === code ? 'bg-accent text-onaccent' : 'text-muted'
                }`}
              >
                {code.toUpperCase()}
              </button>
            ))}
            <span className="mx-1 h-5 w-px bg-line/15" />
            <button onClick={toggleTheme} className="grid h-8 w-8 place-items-center text-muted" aria-label="Mavzu">
              {theme === 'dark' ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
          </div>
          <button
            onClick={() => switchTab('profile')}
            className="grid h-10 w-10 place-items-center overflow-hidden rounded-full border border-accent/30 bg-accent/10 font-bold text-accent"
            aria-label="Profil"
          >
            {telegramUser?.photo_url ? <img src={telegramUser.photo_url} alt="" className="h-full w-full object-cover" /> : initial}
          </button>
        </div>
      </div>
    </header>
  )
}

const NAV: { tab: Tab; icon: typeof House; label: 'nav.home' | 'nav.bonus' | 'nav.bookings' | 'nav.profile' }[] = [
  { tab: 'home', icon: House, label: 'nav.home' },
  { tab: 'bonus', icon: Gift, label: 'nav.bonus' },
  { tab: 'bookings', icon: CalendarDays, label: 'nav.bookings' },
  { tab: 'profile', icon: User, label: 'nav.profile' },
]

const TAB_OF_ROUTE: Record<string, Tab> = {
  home: 'home', stadium: 'home', book: 'home', bonus: 'bonus', bookings: 'bookings',
  profile: 'profile', owner: 'profile', admin: 'profile', adminEdit: 'profile',
}

export function BottomNav() {
  const { route, switchTab, t } = useApp()
  const active = TAB_OF_ROUTE[route.name]

  return (
    <nav className="fixed inset-x-0 bottom-0 z-40 px-3 pb-[max(0.75rem,env(safe-area-inset-bottom))]">
      <div className="mx-auto grid max-w-xl grid-cols-4 gap-1 rounded-3xl border border-line/[0.08] bg-surface/95 p-1.5 shadow-2xl backdrop-blur-xl">
        {NAV.map(({ tab, icon: Icon, label }) => {
          const isActive = active === tab
          return (
            <button
              key={tab}
              onClick={() => {
                haptic.select()
                switchTab(tab)
              }}
              className={`flex flex-col items-center gap-1 rounded-2xl py-2.5 text-[11px] font-semibold transition ${
                isActive ? 'bg-accent/15 text-accent shadow-[0_0_24px_-6px_rgb(var(--accent)/0.6)]' : 'text-ink/80'
              }`}
            >
              <Icon className="h-5 w-5" strokeWidth={isActive ? 2.4 : 1.8} />
              {t(label)}
            </button>
          )
        })}
      </div>
    </nav>
  )
}

export function Page({ children }: { children: ReactNode }) {
  return <main className="mx-auto max-w-xl px-4 pb-32 pt-4">{children}</main>
}

export function PageTitle({ title, subtitle }: { title: string; subtitle?: string }) {
  return (
    <div className="mb-6 mt-4 text-center">
      <h1 className="text-3xl font-extrabold tracking-tight">{title}</h1>
      {subtitle && <p className="mt-2 text-base text-ink/80">{subtitle}</p>}
    </div>
  )
}
