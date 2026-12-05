import { CalendarDays, Check, ClipboardList, Clock, MessageCircle, Phone, User, X } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { Page, PageTitle } from '../components/Layout'
import { EmptyState, ErrorState, Loading, Segmented, StatusBadge } from '../components/ui'
import { api } from '../lib/api'
import { useApp } from '../lib/app'
import { longDate, money, prettyPhone, telHref, timeRange } from '../lib/format'
import { confirmDialog, haptic, openTelegramLink } from '../lib/telegram'
import type { Booking } from '../lib/types'

type Scope = 'pending' | 'upcoming' | 'all'
type Action = 'confirm' | 'reject' | 'cancel'

function OwnerBookingCard({ booking, onChanged }: { booking: Booking; onChanged: (b: Booking) => void }) {
  const { t, lang, toast } = useApp()
  const [busy, setBusy] = useState<Action | null>(null)

  const act = async (action: Action) => {
    if (action === 'reject' && !(await confirmDialog(t('owner.rejectConfirm')))) return
    if (action === 'cancel' && !(await confirmDialog(t('owner.cancelConfirm')))) return
    setBusy(action)
    try {
      onChanged(await api.ownerAction(booking.id, action))
      haptic.success()
      toast(t('owner.done'))
    } catch (e) {
      haptic.error()
      toast((e as Error).message, 'error')
    } finally {
      setBusy(null)
    }
  }

  const username = booking.customer?.username
  return (
    <article className="card p-5">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="text-sm font-semibold text-accent">{booking.stadium.name}</div>
          <h2 className="mt-1 flex items-center gap-2 text-lg font-extrabold">
            <User className="h-4 w-4 shrink-0 text-muted" />
            <span className="truncate">{booking.customer_name}</span>
          </h2>
        </div>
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

      <div className="mt-3 flex items-center justify-between text-sm">
        <a href={telHref(booking.customer_phone)} className="font-semibold">{prettyPhone(booking.customer_phone)}</a>
        <span className="font-extrabold text-accent">{money(booking.payable)} {t('common.currency')}</span>
      </div>
      {booking.bonus_used > 0 && (
        <p className="mt-1 text-right text-xs text-muted">
          {money(booking.total_price)} − 🎁 {money(booking.bonus_used)} ({t('bonus.discount').toLowerCase()})
        </p>
      )}
      {booking.comment && <p className="mt-3 rounded-2xl bg-surface2 p-3 text-sm text-ink/90">💬 {booking.comment}</p>}

      <div className="mt-4 flex flex-wrap gap-2">
        <a href={telHref(booking.customer_phone)} className="btn-ghost flex-1 py-2.5 text-sm">
          <Phone className="h-4 w-4" /> {t('owner.call')}
        </a>
        {username && (
          <button onClick={() => openTelegramLink(`https://t.me/${username}`)} className="btn-ghost flex-1 py-2.5 text-sm">
            <MessageCircle className="h-4 w-4" /> {t('owner.write')}
          </button>
        )}
      </div>

      {booking.status === 'pending' && (
        <div className="mt-2 grid grid-cols-2 gap-2">
          <button onClick={() => act('reject')} disabled={!!busy} className="btn-ghost py-3 text-red-400">
            <X className="h-4 w-4" /> {t('owner.reject')}
          </button>
          <button onClick={() => act('confirm')} disabled={!!busy} className="btn-primary py-3">
            <Check className="h-4 w-4" /> {t('owner.confirm')}
          </button>
        </div>
      )}
      {booking.status === 'confirmed' && (
        <button onClick={() => act('cancel')} disabled={!!busy} className="btn-ghost mt-2 w-full py-2.5 text-sm text-red-400">
          {t('owner.cancel')}
        </button>
      )}
    </article>
  )
}

export function OwnerPage() {
  const { t } = useApp()
  const [scope, setScope] = useState<Scope>('pending')
  const [bookings, setBookings] = useState<Booking[] | null>(null)
  const [loadedScope, setLoadedScope] = useState<Scope | null>(null)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(() => {
    setError(null)
    api
      .ownerBookings(scope)
      .then((data) => {
        setBookings(data)
        setLoadedScope(scope)
      })
      .catch((e: Error) => setError(e.message))
  }, [scope])
  useEffect(load, [load])

  const replaceBooking = (updated: Booking) =>
    setBookings((current) => current?.map((b) => (b.id === updated.id ? updated : b)) ?? null)

  return (
    <Page>
      <PageTitle title={t('owner.title')} />
      <Segmented
        value={scope}
        onChange={setScope}
        options={[
          { value: 'pending', label: t('owner.pending') },
          { value: 'upcoming', label: t('owner.upcoming') },
          { value: 'all', label: t('owner.all') },
        ]}
      />
      <div className="mt-5">
        {error ? (
          <ErrorState message={error} onRetry={load} />
        ) : !bookings || loadedScope !== scope ? (
          <Loading />
        ) : bookings.length === 0 ? (
          <EmptyState icon={<ClipboardList className="h-8 w-8" />} title={t('owner.empty')} />
        ) : (
          <div className="space-y-4">
            {bookings.map((booking) => (
              <OwnerBookingCard key={booking.id} booking={booking} onChanged={replaceBooking} />
            ))}
          </div>
        )}
      </div>
    </Page>
  )
}
