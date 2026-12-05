import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { api, canAuthenticate } from './lib/api'
import { AppContext, type AppState, type Route, type Tab, type Theme } from './lib/app'
import { translate, type TranslationKey } from './lib/i18n'
import { applyTelegramColors, setBackButton, telegramUser } from './lib/telegram'
import type { Lang, Me } from './lib/types'

const THEME_BG: Record<Theme, string> = { dark: '#121212', light: '#f4f5f7' }

function initialLang(): Lang {
  const saved = localStorage.getItem('lang')
  if (saved === 'uz' || saved === 'ru') return saved
  return telegramUser?.language_code === 'ru' ? 'ru' : 'uz'
}

function initialTheme(): Theme {
  const saved = localStorage.getItem('theme')
  if (saved === 'dark' || saved === 'light') return saved
  return 'dark'
}

/** Bot xabaridagi tugmalar ?tab=bookings / ?tab=owner bilan ochadi */
function initialStack(): Route[] {
  const tab = new URLSearchParams(window.location.search).get('tab')
  if (tab === 'bookings') return [{ name: 'bookings' }]
  if (tab === 'bonus') return [{ name: 'bonus' }]
  if (tab === 'owner') return [{ name: 'profile' }, { name: 'owner' }]
  if (tab === 'admin') return [{ name: 'profile' }, { name: 'admin' }]
  return [{ name: 'home' }]
}

export function AppProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<Lang>(initialLang)
  const [theme, setTheme] = useState<Theme>(initialTheme)
  const [me, setMe] = useState<Me | null>(null)
  const [meLoading, setMeLoading] = useState(canAuthenticate)
  const [stack, setStack] = useState<Route[]>(initialStack)
  const [toastState, setToastState] = useState<{ message: string; kind: 'success' | 'error'; id: number } | null>(null)
  const scrollPositions = useRef<number[]>([])

  // Mavzu
  useEffect(() => {
    document.documentElement.dataset.theme = theme
    document.querySelector('meta[name="theme-color"]')?.setAttribute('content', THEME_BG[theme])
    applyTelegramColors(THEME_BG[theme])
    localStorage.setItem('theme', theme)
  }, [theme])

  useEffect(() => {
    document.documentElement.lang = lang
  }, [lang])

  const refreshMe = useCallback(async () => {
    if (!canAuthenticate) return
    try {
      setMe(await api.me())
    } catch {
      setMe(null)
    } finally {
      setMeLoading(false)
    }
  }, [])

  useEffect(() => {
    void refreshMe()
  }, [refreshMe])

  const setLang = useCallback(
    (next: Lang) => {
      setLangState(next)
      localStorage.setItem('lang', next)
      // Bot xabarlari ham shu tilda kelishi uchun profilga saqlaymiz
      if (me && me.language !== next) {
        api.updateMe({ language: next }).then(setMe).catch(() => {})
      }
    },
    [me],
  )

  const toast = useCallback((message: string, kind: 'success' | 'error' = 'success') => {
    setToastState({ message, kind, id: Date.now() })
  }, [])

  useEffect(() => {
    if (!toastState) return
    const timer = window.setTimeout(() => setToastState(null), 2600)
    return () => window.clearTimeout(timer)
  }, [toastState])

  // Navigatsiya (sahifalar steki)
  const push = useCallback((route: Route) => {
    setStack((current) => {
      scrollPositions.current[current.length - 1] = window.scrollY
      return [...current, route]
    })
    window.scrollTo(0, 0)
  }, [])

  const replace = useCallback((route: Route) => {
    setStack((current) => [...current.slice(0, -1), route])
  }, [])

  const back = useCallback(() => {
    setStack((current) => {
      if (current.length <= 1) return current
      const next = current.slice(0, -1)
      const y = scrollPositions.current[next.length - 1] ?? 0
      requestAnimationFrame(() => window.scrollTo(0, y))
      return next
    })
  }, [])

  const switchTab = useCallback((tab: Tab) => {
    setStack([{ name: tab }])
    window.scrollTo(0, 0)
  }, [])

  const canGoBack = stack.length > 1
  useEffect(() => setBackButton(canGoBack, back), [canGoBack, back])

  const value = useMemo<AppState>(
    () => ({
      lang,
      setLang,
      theme,
      toggleTheme: () => setTheme((current) => (current === 'dark' ? 'light' : 'dark')),
      t: (key: TranslationKey, vars?: Record<string, string | number>) => translate(lang, key, vars),
      me,
      meLoading,
      refreshMe,
      route: stack[stack.length - 1],
      canGoBack,
      push,
      replace,
      back,
      switchTab,
      toast,
    }),
    [lang, setLang, theme, me, meLoading, refreshMe, stack, canGoBack, push, replace, back, switchTab, toast],
  )

  return (
    <AppContext.Provider value={value}>
      {children}
      {toastState && (
        <div className="pointer-events-none fixed inset-x-0 top-20 z-[60] flex justify-center px-4">
          <div
            key={toastState.id}
            className={`rounded-2xl px-4 py-3 text-sm font-semibold shadow-2xl ${
              toastState.kind === 'error' ? 'bg-red-500 text-white' : 'bg-accent text-onaccent'
            }`}
          >
            {toastState.message}
          </div>
        </div>
      )}
    </AppContext.Provider>
  )
}
