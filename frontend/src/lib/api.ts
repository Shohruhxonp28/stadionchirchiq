import { inTelegram, webApp } from './telegram'
import type { AdminStadium, BonusSummary, Booking, Me, SlotsResponse, Stadium } from './types'

const DEV_USER_ID = import.meta.env.DEV ? (import.meta.env.VITE_DEV_USER_ID as string | undefined) : undefined

/** Foydalanuvchi kimligini serverga isbotlay olamizmi (Telegram ichida yoki dev rejimida). */
export const canAuthenticate = inTelegram || Boolean(DEV_USER_ID)

export class ApiError extends Error {
  status: number
  constructor(message: string, status: number) {
    super(message)
    this.status = status
  }
}

function firstMessage(payload: unknown): string | null {
  if (!payload) return null
  if (typeof payload === 'string') return payload
  if (Array.isArray(payload)) return firstMessage(payload[0])
  if (typeof payload === 'object') {
    const record = payload as Record<string, unknown>
    if ('detail' in record) return firstMessage(record.detail)
    for (const value of Object.values(record)) {
      const message = firstMessage(value)
      if (message) return message
    }
  }
  return null
}

async function request<T>(path: string, options: { method?: string; json?: unknown; form?: FormData } = {}): Promise<T> {
  const headers: Record<string, string> = { Accept: 'application/json' }
  if (inTelegram && webApp) headers.Authorization = `tma ${webApp.initData}`
  else if (DEV_USER_ID) headers['X-Dev-User-Id'] = DEV_USER_ID

  let body: BodyInit | undefined
  if (options.form) body = options.form
  else if (options.json !== undefined) {
    headers['Content-Type'] = 'application/json'
    body = JSON.stringify(options.json)
  }

  let response: Response
  try {
    response = await fetch(path, { method: options.method ?? 'GET', headers, body })
  } catch {
    throw new ApiError("Internet bilan aloqa yo'q / Нет соединения", 0)
  }
  if (response.status === 204) return undefined as T
  const payload = await response.json().catch(() => null)
  if (!response.ok) {
    throw new ApiError(firstMessage(payload) ?? `Xatolik (${response.status})`, response.status)
  }
  return payload as T
}

export interface BookingInput {
  stadium_id: number
  date: string
  start_hour: number
  end_hour: number
  customer_name: string
  customer_phone: string
  comment: string
  use_bonus: boolean
}

export type StadiumInput = Partial<Omit<AdminStadium, 'id' | 'photos' | 'owner' | 'owner_notified'>>

export const api = {
  stadiums: () => request<Stadium[]>('/api/stadiums/'),
  stadium: (id: number) => request<Stadium>(`/api/stadiums/${id}/`),
  slots: (id: number, date: string) => request<SlotsResponse>(`/api/stadiums/${id}/slots/?date=${date}`),

  me: () => request<Me>('/api/me/'),
  updateMe: (data: Partial<Pick<Me, 'phone' | 'language'>>) => request<Me>('/api/me/', { method: 'PATCH', json: data }),

  bonus: () => request<BonusSummary>('/api/bonus/'),

  myBookings: () => request<Booking[]>('/api/bookings/'),
  createBooking: (data: BookingInput) => request<Booking>('/api/bookings/', { method: 'POST', json: data }),
  cancelBooking: (id: number) => request<Booking>(`/api/bookings/${id}/cancel/`, { method: 'POST' }),

  ownerBookings: (scope: 'pending' | 'upcoming' | 'all') => request<Booking[]>(`/api/owner/bookings/?scope=${scope}`),
  ownerAction: (id: number, action: 'confirm' | 'reject' | 'cancel') =>
    request<Booking>(`/api/owner/bookings/${id}/${action}/`, { method: 'POST' }),

  adminStadiums: () => request<AdminStadium[]>('/api/admin/stadiums/'),
  adminStadium: (id: number) => request<AdminStadium>(`/api/admin/stadiums/${id}/`),
  adminCreate: (data: StadiumInput) => request<AdminStadium>('/api/admin/stadiums/', { method: 'POST', json: data }),
  adminUpdate: (id: number, data: StadiumInput) =>
    request<AdminStadium>(`/api/admin/stadiums/${id}/`, { method: 'PATCH', json: data }),
  adminDelete: (id: number) => request<void>(`/api/admin/stadiums/${id}/`, { method: 'DELETE' }),
  adminUploadPhotos: (id: number, files: File[]) => {
    const form = new FormData()
    files.forEach((file) => form.append('images', file))
    return request<AdminStadium>(`/api/admin/stadiums/${id}/photos/`, { method: 'POST', form })
  },
  adminInvite: (id: number) => request<{ link: string }>(`/api/admin/stadiums/${id}/invite/`, { method: 'POST' }),
  adminDeletePhoto: (photoId: number) => request<AdminStadium>(`/api/admin/photos/${photoId}/`, { method: 'DELETE' }),
  adminCoverPhoto: (photoId: number) => request<AdminStadium>(`/api/admin/photos/${photoId}/cover/`, { method: 'POST' }),
}
