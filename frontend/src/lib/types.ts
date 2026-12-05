export type Lang = 'uz' | 'ru'

export interface Photo {
  id: number
  url: string
  width: number
  height: number
}

export type Roof = 'open' | 'covered'
export type Surface = 'artificial' | 'natural'

export interface Stadium {
  id: number
  name: string
  address: string
  description: string
  price_per_hour: number
  open_hour: number
  close_hour: number
  size: string
  roof: Roof
  surface: Surface
  phone: string
  phone2: string
  latitude: string | null
  longitude: string | null
  photos: Photo[]
}

export interface AdminStadium extends Stadium {
  owner_telegram_id: number | null
  owner_name: string
  owner: { known: boolean; full_name: string; username: string } | null
  is_active: boolean
  sort_order: number
  owner_notified?: boolean | null
}

export type SlotStatus = 'free' | 'pending' | 'booked' | 'past'

export interface Slot {
  hour: number
  status: SlotStatus
}

export interface SlotsResponse {
  date: string
  open_hour: number
  close_hour: number
  price_per_hour: number
  slots: Slot[]
}

export type BookingStatus = 'pending' | 'confirmed' | 'rejected' | 'cancelled'

export interface Booking {
  id: number
  stadium: { id: number; name: string; address: string; phone: string; phone2: string }
  date: string
  start_hour: number
  end_hour: number
  hours: number
  total_price: number
  status: BookingStatus
  customer_name: string
  customer_phone: string
  comment: string
  created_at: string
  can_cancel: boolean
  bonus_used: number
  bonus_earned: number
  payable: number
  customer?: { telegram_id: number; username: string; full_name: string }
}

export interface Me {
  telegram_id: number
  first_name: string
  last_name: string
  username: string
  phone: string
  language: Lang
  is_admin: boolean
  owned_stadiums: { id: number; name: string }[]
  bonus_balance: number
  bonus_max_redeem_percent: number
}

export interface BonusLevel {
  code: 'bronze' | 'silver' | 'gold' | 'platinum'
  hours: number
  percent: number
  name: Record<Lang, string>
  hours_left?: number
}

export type BonusKind = 'earn' | 'spend' | 'refund' | 'revoke' | 'manual'

export interface BonusSummary {
  enabled: boolean
  balance: number
  hours_played: number
  level: BonusLevel
  next_level: BonusLevel | null
  levels: BonusLevel[]
  max_redeem_percent: number
  welcome_bonus: number
  history: { id: number; kind: BonusKind; amount: number; note: string; created_at: string; stadium: string | null; booking_id: number | null }[]
}
