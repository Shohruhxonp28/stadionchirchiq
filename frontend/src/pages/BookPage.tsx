import { CalendarCheck, CircleCheck, Gift, MapPin, RefreshCw } from 'lucide-react'
import { useCallback, useEffect, useMemo, useState, type FormEvent } from 'react'
import { Page } from '../components/Layout'
import { ErrorState, Loading, Sheet, Spinner } from '../components/ui'
import { api, canAuthenticate } from '../lib/api'
import { useApp } from '../lib/app'
import { hourLabel, hoursText, isoDate, longDate, money, monthShort, nextDays, timeRange, weekdayShort } from '../lib/format'
import { haptic, telegramUser } from '../lib/telegram'
import type { Booking, Slot, SlotsResponse, Stadium } from '../lib/types'

const MAX_HOURS = 6
const DAYS_AHEAD = 14

type Selection = { start: number; end: number } | null

function nextSelection(selection: Selection, hour: number): Selection | 'too-long' {
  if (!selection) return { start: hour, end: hour + 1 }
  const { start, end } = selection
  if (hour === end || hour === start - 1) {
    const next = hour === end ? { start, end: end + 1 } : { start: start - 1, end }
    return next.end - next.start > MAX_HOURS ? 'too-long' : next
  }
  if (hour >= start && hour < end) {
    if (end - start === 1) return null
    if (hour === start) return { start: start + 1, end }
    if (hour === end - 1) return { start, end: end - 1 }
  }
  return { start: hour, end: hour + 1 }
}

function SlotButton({ slot, selected, onClick }: { slot: Slot; selected: boolean; onClick: () => void }) {
  const { t } = useApp()
  const style = selected
    ? 'bg-accent text-onaccent border-accent shadow-[0_0_20px_-6px_rgb(var(--accent)/0.8)]'
    : {
        free: 'bg-surface border-line/10',
        pending: 'bg-amber-400/10 border-amber-400/20 text-amber-400',
        booked: 'bg-red-500/10 border-red-500/20 text-red-400',
        past: 'bg-surface border-line/5 opacity-40',
      }[slot.status]
  const label = selected ? '✓' : t(`book.${slot.status}`)
  return (
    <button onClick={onClick} disabled={slot.status === 'past'} className={`rounded-2xl border px-2 py-3 text-center transition ${style}`}>
      <div className={`text-base font-extrabold ${slot.status === 'past' && !selected ? 'line-through' : ''}`}>{hourLabel(slot.hour)}</div>
      <div className={`text-[11px] font-semibold ${selected ? '' : slot.status === 'free' ? 'text-muted' : ''}`}>{label}</div>
    </button>
  )
}

export function BookPage({ id }: { id: number }) {
  const { t, lang, me, toast, switchTab, refreshMe } = useApp()
  const days = useMemo(() => nextDays(DAYS_AHEAD), [])
  const [stadium, setStadium] = useState<Stadium | null>(null)
  const [stadiumError, setStadiumError] = useState<string | null>(null)
  const [date, setDate] = useState(() => isoDate(days[0]))
  const [slots, setSlots] = useState<SlotsResponse | null>(null)
  const [slotsError, setSlotsError] = useState<string | null>(null)
  const [selection, setSelection] = useState<Selection>(null)
  const [formOpen, setFormOpen] = useState(false)
  const [name, setName] = useState('')
  const [phone, setPhone] = useState('')
  const [comment, setComment] = useState('')
  const [useBonus, setUseBonus] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [created, setCreated] = useState<Booking | null>(null)

  const loadStadium = useCallback(() => {
    setStadiumError(null)
    api.stadium(id).then(setStadium).catch((e: Error) => setStadiumError(e.message))
  }, [id])
  useEffect(loadStadium, [loadStadium])

  const loadSlots = useCallback(() => {
    api
      .slots(id, date)
      .then((data) => {
        setSlotsError(null)
        setSlots(data)
      })
      .catch((e: Error) => setSlotsError(e.message))
  }, [id, date])
  useEffect(loadSlots, [loadSlots])

  // Ilovaga qaytganda (masalan, boshqa oynadan) bo'sh vaqtlarni yangilaymiz
  useEffect(() => {
    const onVisible = () => document.visibilityState === 'visible' && loadSlots()
    document.addEventListener('visibilitychange', onVisible)
    return () => document.removeEventListener('visibilitychange', onVisible)
  }, [loadSlots])

  const currentSlots = slots?.date === date ? slots : null
  const freeCount = currentSlots?.slots.filter((s) => s.status === 'free').length ?? 0

  const pickDate = (value: string) => {
    haptic.select()
    setDate(value)
    setSelection(null)
  }

  const tapSlot = (slot: Slot) => {
    if (slot.status !== 'free') {
      haptic.error()
      return
    }
    const next = nextSelection(selection, slot.hour)
    if (next === 'too-long') {
      toast(lang === 'ru' ? `Максимум ${MAX_HOURS} ч. за раз` : `Bir martada ko'pi bilan ${MAX_HOURS} soat`, 'error')
      return
    }
    // Tanlangan oraliqda band soat bo'lmasligi kerak
    if (next && currentSlots?.slots.some((s) => s.hour >= next.start && s.hour < next.end && s.status !== 'free')) {
      setSelection({ start: slot.hour, end: slot.hour + 1 })
    } else {
      setSelection(next)
    }
    haptic.select()
  }

  const openForm = () => {
    if (!canAuthenticate) {
      toast(t('common.openInTelegram'), 'error')
      return
    }
    if (!name) setName(me?.first_name || telegramUser?.first_name || '')
    if (!phone) setPhone(me?.phone || '+998 ')
    setCreated(null)
    setFormOpen(true)
  }

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    if (!selection || !stadium) return
    setSubmitting(true)
    try {
      const booking = await api.createBooking({
        stadium_id: stadium.id, date, start_hour: selection.start, end_hour: selection.end,
        customer_name: name.trim(), customer_phone: phone.trim(), comment: comment.trim(),
        use_bonus: useBonus,
      })
      haptic.success()
      setCreated(booking)
      setSelection(null)
      setComment('')
      setUseBonus(false)
      loadSlots()
      void refreshMe()
    } catch (e) {
      haptic.error()
      toast((e as Error).message, 'error')
      loadSlots()
    } finally {
      setSubmitting(false)
    }
  }

  if (stadiumError) return <Page><ErrorState message={stadiumError} onRetry={loadStadium} /></Page>
  if (!stadium) return <Page><Loading /></Page>

  const hours = selection ? selection.end - selection.start : 0
  const total = hours * stadium.price_per_hour
  const bonusBalance = me?.bonus_balance ?? 0
  const bonusDiscount = Math.max(0, Math.min(bonusBalance, Math.floor((total * (me?.bonus_max_redeem_percent ?? 0)) / 100)))
  const discount = useBonus ? bonusDiscount : 0

  return (
    <Page>
      <div className="card flex items-center gap-4 p-3">
        {stadium.photos[0] ? (
          <img src={stadium.photos[0].url} alt="" className="h-16 w-20 rounded-2xl object-cover" />
        ) : (
          <div className="h-16 w-20 rounded-2xl bg-emerald-800" />
        )}
        <div className="min-w-0">
          <h1 className="truncate text-lg font-extrabold">{stadium.name}</h1>
          <p className="flex items-center gap-1 truncate text-sm text-muted">
            <MapPin className="h-3.5 w-3.5 shrink-0" /> {stadium.address}
          </p>
          <p className="text-sm font-bold text-accent">
            {money(stadium.price_per_hour)} {t('common.currency')} / {t('common.perHour')}
          </p>
        </div>
      </div>

      <h2 className="mb-3 mt-7 text-lg font-extrabold">{t('book.pickDate')}</h2>
      <div className="no-scrollbar -mx-4 flex gap-2 overflow-x-auto px-4 pb-1">
        {days.map((day, i) => {
          const value = isoDate(day)
          const active = value === date
          return (
            <button
              key={value}
              onClick={() => pickDate(value)}
              className={`flex w-[4.5rem] shrink-0 flex-col items-center rounded-2xl border py-2.5 transition ${
                active ? 'border-accent bg-accent text-onaccent' : 'border-line/10 bg-surface'
              }`}
            >
              <span className={`text-[11px] font-semibold ${active ? '' : 'text-muted'}`}>
                {i === 0 ? t('common.today') : i === 1 ? t('common.tomorrow') : weekdayShort(day, lang)}
              </span>
              <span className="text-xl font-extrabold">{day.getDate()}</span>
              <span className={`text-[11px] ${active ? '' : 'text-muted'}`}>{monthShort(day, lang)}</span>
            </button>
          )
        })}
      </div>

      <div className="mb-3 mt-7 flex items-center justify-between">
        <h2 className="text-lg font-extrabold">{t('book.pickTime')}</h2>
        <button onClick={loadSlots} className="grid h-9 w-9 place-items-center rounded-full bg-surface2 text-muted" aria-label="Yangilash">
          <RefreshCw className="h-4 w-4" />
        </button>
      </div>
      <p className="mb-4 text-sm text-muted">{t('book.hint')}</p>

      <div className="mb-4 flex flex-wrap gap-x-4 gap-y-2 text-xs font-semibold text-muted">
        <span className="flex items-center gap-1.5"><i className="h-3 w-3 rounded border border-line/20 bg-surface" />{t('book.free')}</span>
        <span className="flex items-center gap-1.5"><i className="h-3 w-3 rounded bg-accent" />✓</span>
        <span className="flex items-center gap-1.5"><i className="h-3 w-3 rounded bg-amber-400/60" />{t('book.pending')}</span>
        <span className="flex items-center gap-1.5"><i className="h-3 w-3 rounded bg-red-500/60" />{t('book.booked')}</span>
      </div>

      {slotsError ? (
        <ErrorState message={slotsError} onRetry={loadSlots} />
      ) : !currentSlots ? (
        <Loading />
      ) : (
        <>
          {freeCount === 0 && <p className="mb-3 rounded-2xl bg-surface p-4 text-center text-muted">{t('book.closed')}</p>}
          <div className="grid grid-cols-3 gap-2.5 sm:grid-cols-4">
            {currentSlots.slots.map((slot) => (
              <SlotButton
                key={slot.hour}
                slot={slot}
                selected={!!selection && slot.hour >= selection.start && slot.hour < selection.end}
                onClick={() => tapSlot(slot)}
              />
            ))}
          </div>
        </>
      )}

      {selection && (
        <div className="fixed inset-x-0 bottom-[5.75rem] z-30 px-3">
          <div className="mx-auto flex max-w-xl items-center justify-between gap-3 rounded-3xl border border-accent/25 bg-surface/95 p-3 pl-5 shadow-2xl backdrop-blur-xl">
            <div className="min-w-0">
              <div className="truncate font-extrabold">{timeRange(selection.start, selection.end)}</div>
              <div className="text-sm text-muted">
                {hoursText(hours, lang)} · <span className="font-bold text-accent">{money(total)} {t('common.currency')}</span>
              </div>
            </div>
            <button className="btn-primary shrink-0" onClick={openForm}>
              {t('book.continue')}
            </button>
          </div>
        </div>
      )}

      <Sheet open={formOpen} onClose={() => setFormOpen(false)} title={created ? undefined : t('book.formTitle')}>
        {created ? (
          <div className="flex flex-col items-center px-2 pb-2 pt-4 text-center">
            <CircleCheck className="h-16 w-16 text-accent" />
            <h2 className="mt-4 text-2xl font-extrabold">{t('book.sentTitle')}</h2>
            <p className="mt-2 text-muted">{t('book.sentText')}</p>
            <div className="mt-5 w-full rounded-2xl bg-surface2 p-4 text-left">
              <div className="font-bold">{created.stadium.name}</div>
              <div className="mt-1 text-sm text-muted">{longDate(created.date, lang)}</div>
              <div className="mt-1 flex justify-between text-sm">
                <span>{timeRange(created.start_hour, created.end_hour)}</span>
                <span className="font-bold text-accent">{money(created.payable)} {t('common.currency')}</span>
              </div>
              {created.bonus_used > 0 && (
                <div className="mt-1 flex justify-between text-xs text-muted">
                  <span>{t('bonus.discount')}</span>
                  <span>−{money(created.bonus_used)}</span>
                </div>
              )}
            </div>
            <button className="btn-primary mt-5 w-full" onClick={() => switchTab('bookings')}>
              <CalendarCheck className="h-5 w-5" />
              {t('book.myBookings')}
            </button>
            <button className="btn-ghost mt-2 w-full" onClick={() => setFormOpen(false)}>
              {t('common.close')}
            </button>
          </div>
        ) : (
          selection && (
            <form onSubmit={submit} className="space-y-4">
              <div className="rounded-2xl bg-surface2 p-4">
                <div className="font-bold">{stadium.name}</div>
                <div className="mt-1 text-sm text-muted">{longDate(date, lang)}</div>
                <div className="mt-1 flex justify-between">
                  <span>{timeRange(selection.start, selection.end)} ({hoursText(hours, lang)})</span>
                  <span className={discount ? 'text-muted line-through' : 'font-extrabold text-accent'}>
                    {money(total)} {t('common.currency')}
                  </span>
                </div>
                {discount > 0 && (
                  <>
                    <div className="mt-1 flex justify-between text-sm text-accent">
                      <span>{t('bonus.discount')}</span>
                      <span>−{money(discount)}</span>
                    </div>
                    <div className="mt-1 flex justify-between font-extrabold">
                      <span>{t('bonus.payable')}</span>
                      <span className="text-accent">{money(total - discount)} {t('common.currency')}</span>
                    </div>
                  </>
                )}
              </div>
              {bonusDiscount > 0 && (
                <label className="flex cursor-pointer items-center gap-3 rounded-2xl border border-accent/25 bg-accent/[0.06] p-4">
                  <Gift className="h-6 w-6 shrink-0 text-accent" />
                  <span className="min-w-0 flex-1">
                    <span className="block font-bold">{t('bonus.use')} (−{money(bonusDiscount)})</span>
                    <span className="text-xs text-muted">{t('bonus.useHint', { balance: money(bonusBalance) })}</span>
                  </span>
                  <input type="checkbox" checked={useBonus} onChange={(e) => setUseBonus(e.target.checked)} className="h-6 w-6 accent-[rgb(var(--accent))]" />
                </label>
              )}
              <label className="block">
                <span className="label">{t('book.name')}</span>
                <input value={name} onChange={(e) => setName(e.target.value)} required maxLength={128} autoComplete="name" />
              </label>
              <label className="block">
                <span className="label">{t('book.phone')}</span>
                <input value={phone} onChange={(e) => setPhone(e.target.value)} required type="tel" inputMode="tel" maxLength={32} autoComplete="tel" />
              </label>
              <label className="block">
                <span className="label">{t('book.comment')}</span>
                <textarea value={comment} onChange={(e) => setComment(e.target.value)} rows={2} maxLength={300} />
              </label>
              <button type="submit" className="btn-primary w-full py-4 text-lg" disabled={submitting}>
                {submitting ? <Spinner className="h-5 w-5 text-onaccent" /> : t('book.send')}
              </button>
            </form>
          )
        )}
      </Sheet>
    </Page>
  )
}
