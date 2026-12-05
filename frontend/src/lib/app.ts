import { createContext, useContext } from 'react'
import type { TranslationKey } from './i18n'
import type { Lang, Me } from './types'

export type Tab = 'home' | 'bonus' | 'bookings' | 'profile'

export type Route =
  | { name: Tab }
  | { name: 'stadium'; id: number }
  | { name: 'book'; id: number }
  | { name: 'owner' }
  | { name: 'admin' }
  | { name: 'adminEdit'; id?: number }

export type Theme = 'dark' | 'light'

export interface AppState {
  lang: Lang
  setLang(lang: Lang): void
  theme: Theme
  toggleTheme(): void
  t(key: TranslationKey, vars?: Record<string, string | number>): string

  me: Me | null
  meLoading: boolean
  refreshMe(): Promise<void>

  route: Route
  canGoBack: boolean
  push(route: Route): void
  replace(route: Route): void
  back(): void
  switchTab(tab: Tab): void

  toast(message: string, kind?: 'success' | 'error'): void
}

export const AppContext = createContext<AppState | null>(null)

export function useApp(): AppState {
  const value = useContext(AppContext)
  if (!value) throw new Error('useApp must be used inside AppProvider')
  return value
}
