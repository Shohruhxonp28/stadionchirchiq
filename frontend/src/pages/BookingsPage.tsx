import { CalendarDays, Clock, MapPin, Phone } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { Page, PageTitle } from '../components/Layout'
import { EmptyState, ErrorState, Loading, StatusBadge } from '../components/ui'
import { api, canAuthenticate } from '../lib/api'
import { useApp } from '../lib/app'
import { longDate, money, prettyPhone, telHref, timeRange } from '../lib/format'
import { confirmDialog, haptic } from '../lib/telegram'
import type { Booking } from '../lib/types'

function BookingCard({ booking, onChanged }: { booking: Booking; onChanged: (b: Booking) => void }) {
  const { t, lang, toast, push } = useApp()
  const [busy, setBusy] = useState(false)

  const cancel = async () => {
    if (!(await confirmDialog(t('bookings.cancelConfirm')))) return
    setBusy(true)
    try {
      onChanged(await api.cancelBooking(booking.id))
      haptic.success()
      toast(t('bookings.cancelled'))
    } catch (e) {
      haptic.error()
      toast((e as Error).message, 'error')
    } finally {
      setBusy(false)
    }
  }

  const inactive = booking.status === 'rejected' || booking.status === 'cancelled'

  return (
    <article className={`card p-5 ${inactive ? 'opacity-60' : ''}`}>
      <div className="flex items-start justify-between gap-3">
        <button className="min-w-0 text-left" onClick={() => push({ name: 'stadium', id: booking.stadium.id })}>
          <h2 className="truncate text-lg font-extrabold text-accent">{booking.stadium.name}</h2>
          <p className="mt-1 flex items-center gap-1.5 truncate text-sm text-muted">
            <MapPin className="h-3.5 w-3.5 shrink-0" />
            {booking.stadium.address}
          </p>
        </button>
        <StatusBadge status={booking.status} />
      </div>

      <div className="mt-4 grid grid-cols-2 gap-2 text-sm">
        <div className="flex items-center gap-2 rounded-2xl bg-surface2 px-3 py-2.5">
          <CalendarDays className="h-4 w-4 shrink-0 text-accent" />
          <span className="font-semibold">{longDate(booking.date, lang)}</span>
        </div>
        <div className="flex items-center gap-2 rounded-2xl bg-surface2 px-3 py-2.5">
          <Clock className="h-4 w-4 shrink-0 text-accent" />
          <span className="font-semibold">{timeRange(booking.start_hour, booking.end_hour)}</span>
        </div>
      </div>

      <div className="mt-4 flex items-center justify-between gap-3">
        <div>
          <div className="text-xs text-muted">{t('book.total')}</div>
          <div className="text-lg font-extrabold">
            {money(booking.payable)} <span className="text-sm font-semibold text-muted">{t('common.currency')}</span>
          </div>
          {booking.bonus_used > 0 && (
            <div className="text-xs text-muted">🎁 −{money(booking.bonus_used)} ({t('bonus.discount').toLowerCase()})</div>
          )}
          {booking.bonus_earned > 0 && (
            <div className="text-xs font-bold text-accent">🎁 {t('bonus.earned', { amount: money(booking.bonus_earned) })}</div>
          )}
        </div>
        <div className="flex gap-2">
          {booking.stadium.phone && !inactive && (
            <a href={telHref(booking.stadium.phone)} className="btn-ghost px-3.5 py-2.5" aria-label={prettyPhone(booking.stadium.phone)}>
              <Phone className="h-4 w-4" />
            </a>
          )}
          {booking.can_cancel && (
            <button onClick={cancel} disabled={busy} className="btn-ghost px-4 py-2.5 text-sm text-red-400">
              {t('common.cancel')}
            </button>
          )}
        </div>
      </div>
    </article>
  )
}

export function BookingsPage() {
  const { t, switchTab } = useApp()
  const [bookings, setBookings] = useState<Booking[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(() => {
    if (!canAuthenticate) return
    setError(null)
    api.myBookings().then(setBookings).catch((e: Error) => setError(e.message))
  }, [])
  useEffect(load, [load])

  const replaceBooking = (updated: Booking) =>
    setBookings((current) => current?.map((b) => (b.id === updated.id ? updated : b)) ?? null)

  return (
    <Page>
      <PageTitle title={t('bookings.title')} />
      {!canAuthenticate ? (
        <EmptyState icon={<CalendarDays className="h-8 w-8" />} title={t('common.openInTelegram')} />
      ) : error ? (
        <ErrorState message={error} onRetry={load} />
      ) : !bookings ? (
        <Loading />
      ) : bookings.length === 0 ? (
        <EmptyState
          icon={<CalendarDays className="h-8 w-8" />}
          title={t('bookings.empty')}
          action={
            <button className="btn-primary mt-2" onClick={() => switchTab('home')}>
              {t('bookings.findField')}
            </button>
          }
        />
      ) : (
        <div className="space-y-4">
          {bookings.map((booking) => (
            <BookingCard key={booking.id} booking={booking} onChanged={replaceBooking} />
          ))}
        </div>
      )}
    </Page>
  )
}
