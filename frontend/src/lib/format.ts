import type { Lang } from './types'

export function money(value: number): string {
  return Math.round(value).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ' ')
}

export function hourLabel(hour: number): string {
  return `${String(hour).padStart(2, '0')}:00`
}

export function timeRange(start: number, end: number): string {
  return `${hourLabel(start)} – ${hourLabel(end)}`
}

export function hoursText(hours: number, lang: Lang): string {
  return lang === 'ru' ? `${hours} ч.` : `${hours} soat`
}

/** Mahalliy sanani YYYY-MM-DD ko'rinishiga keltiradi. */
export function isoDate(date: Date): string {
  const y = date.getFullYear()
  const m = String(date.getMonth() + 1).padStart(2, '0')
  const d = String(date.getDate()).padStart(2, '0')
  return `${y}-${m}-${d}`
}

export function parseIsoDate(value: string): Date {
  const [y, m, d] = value.split('-').map(Number)
  return new Date(y, m - 1, d)
}

const WEEKDAYS_SHORT = {
  uz: ['Yak', 'Dush', 'Sesh', 'Chor', 'Pay', 'Jum', 'Shan'],
  ru: ['Вс', 'Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб'],
}
const WEEKDAYS = {
  uz: ['Yakshanba', 'Dushanba', 'Seshanba', 'Chorshanba', 'Payshanba', 'Juma', 'Shanba'],
  ru: ['Воскресенье', 'Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота'],
}
const MONTHS = {
  uz: ['yanvar', 'fevral', 'mart', 'aprel', 'may', 'iyun', 'iyul', 'avgust', 'sentabr', 'oktabr', 'noyabr', 'dekabr'],
  ru: ['января', 'февраля', 'марта', 'апреля', 'мая', 'июня', 'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря'],
}

export function weekdayShort(date: Date, lang: Lang): string {
  return WEEKDAYS_SHORT[lang][date.getDay()]
}

export function monthShort(date: Date, lang: Lang): string {
  return MONTHS[lang][date.getMonth()].slice(0, 3)
}

/** "6-dekabr, Shanba" / "6 декабря, Суббота" */
export function longDate(value: string, lang: Lang): string {
  const date = parseIsoDate(value)
  const day = lang === 'ru' ? `${date.getDate()} ${MONTHS.ru[date.getMonth()]}` : `${date.getDate()}-${MONTHS.uz[date.getMonth()]}`
  return `${day}, ${WEEKDAYS[lang][date.getDay()]}`
}

export function nextDays(count: number): Date[] {
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  return Array.from({ length: count }, (_, i) => new Date(today.getFullYear(), today.getMonth(), today.getDate() + i))
}

/** Telefon raqamni chiroyli ko'rinishga keltiradi: +998 (95) 889-05-23 */
export function prettyPhone(phone: string): string {
  const digits = phone.replace(/\D/g, '')
  if (digits.length === 12 && digits.startsWith('998')) {
    return `+998 (${digits.slice(3, 5)}) ${digits.slice(5, 8)}-${digits.slice(8, 10)}-${digits.slice(10)}`
  }
  return phone
}

export function telHref(phone: string): string {
  return `tel:${phone.replace(/[^\d+]/g, '')}`
}

/** "41.28, 69.20", Google (@lat,lng) yoki Yandex (ll=lng,lat) havolasidan koordinata ajratadi. */
export function parseCoordinates(input: string): { lat: number; lng: number } | null {
  const text = decodeURIComponent(input.trim())
  if (!text) return null
  const num = '(-?\\d{1,3}\\.\\d+)'
  const yandex = text.match(new RegExp(`(?:ll|pt|whatshere%5Bpoint%5D|point)=${num},${num}`))
  if (yandex) return valid(Number(yandex[2]), Number(yandex[1]))
  const google = text.match(new RegExp(`@${num},${num}`)) ?? text.match(new RegExp(`[?&]q=${num},${num}`))
  if (google) return valid(Number(google[1]), Number(google[2]))
  const plain = text.match(new RegExp(`^${num}\\s*[,; ]\\s*${num}$`))
  if (plain) return valid(Number(plain[1]), Number(plain[2]))
  return null
}

function valid(lat: number, lng: number) {
  return Math.abs(lat) <= 90 && Math.abs(lng) <= 180 ? { lat, lng } : null
}

export function yandexMapEmbed(lat: string | number, lng: string | number): string {
  return `https://yandex.uz/map-widget/v1/?ll=${lng},${lat}&z=16&pt=${lng},${lat},pm2gnm`
}

export function yandexMapLink(lat: string | number, lng: string | number): string {
  return `https://yandex.uz/maps/?pt=${lng},${lat}&z=17&l=map`
}
