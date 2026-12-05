// Telegram Mini App SDK (https://core.telegram.org/bots/webapps) — kerakli qismlar uchun tiplar

export interface TelegramUser {
  id: number
  first_name: string
  last_name?: string
  username?: string
  language_code?: string
  photo_url?: string
}

interface TelegramWebApp {
  initData: string
  initDataUnsafe: { user?: TelegramUser; start_param?: string }
  colorScheme: 'light' | 'dark'
  version: string
  ready(): void
  expand(): void
  isVersionAtLeast(version: string): boolean
  setHeaderColor?(color: string): void
  setBackgroundColor?(color: string): void
  setBottomBarColor?(color: string): void
  disableVerticalSwipes?(): void
  BackButton: { show(): void; hide(): void; onClick(cb: () => void): void; offClick(cb: () => void): void }
  HapticFeedback?: {
    impactOccurred(style: 'light' | 'medium' | 'heavy' | 'rigid' | 'soft'): void
    notificationOccurred(type: 'error' | 'success' | 'warning'): void
    selectionChanged(): void
  }
  showConfirm?(message: string, callback: (ok: boolean) => void): void
  openLink?(url: string): void
  openTelegramLink?(url: string): void
}

declare global {
  interface Window {
    Telegram?: { WebApp?: TelegramWebApp }
  }
}

export const webApp: TelegramWebApp | undefined = window.Telegram?.WebApp

/** Ilova haqiqatan Telegram ichida ochilganmi (SDK brauzerda ham yuklanadi, lekin initData bo'sh bo'ladi). */
export const inTelegram = Boolean(webApp?.initData)

export const telegramUser: TelegramUser | undefined = webApp?.initDataUnsafe?.user

function supports(version: string): boolean {
  return Boolean(inTelegram && webApp?.isVersionAtLeast?.(version))
}

export function initTelegram(): void {
  if (!webApp) return
  webApp.ready()
  webApp.expand()
  if (supports('7.7')) webApp.disableVerticalSwipes?.()
}

export function applyTelegramColors(bg: string): void {
  if (!supports('6.1')) return
  webApp?.setHeaderColor?.(bg)
  webApp?.setBackgroundColor?.(bg)
  if (supports('7.10')) webApp?.setBottomBarColor?.(bg)
}

export const haptic = {
  tap: () => supports('6.1') && webApp?.HapticFeedback?.impactOccurred('light'),
  select: () => supports('6.1') && webApp?.HapticFeedback?.selectionChanged(),
  success: () => supports('6.1') && webApp?.HapticFeedback?.notificationOccurred('success'),
  error: () => supports('6.1') && webApp?.HapticFeedback?.notificationOccurred('error'),
}

export function confirmDialog(message: string): Promise<boolean> {
  if (supports('6.2') && webApp?.showConfirm) {
    return new Promise((resolve) => webApp.showConfirm!(message, resolve))
  }
  return Promise.resolve(window.confirm(message))
}

export function openLink(url: string): void {
  if (inTelegram && webApp?.openLink) webApp.openLink(url)
  else window.open(url, '_blank', 'noopener')
}

export function openTelegramLink(url: string): void {
  if (supports('6.1') && webApp?.openTelegramLink) webApp.openTelegramLink(url)
  else window.open(url, '_blank', 'noopener')
}

export function setBackButton(visible: boolean, onClick: () => void): () => void {
  if (!supports('6.1') || !webApp) return () => {}
  if (visible) {
    webApp.BackButton.onClick(onClick)
    webApp.BackButton.show()
  } else {
    webApp.BackButton.hide()
  }
  return () => webApp.BackButton.offClick(onClick)
}
