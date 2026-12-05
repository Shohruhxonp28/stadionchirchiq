import { CircleAlert, LoaderCircle, X } from 'lucide-react'
import { useEffect, type ReactNode } from 'react'
import { useApp } from '../lib/app'
import type { BookingStatus } from '../lib/types'

export function Spinner({ className = 'h-6 w-6' }: { className?: string }) {
  return <LoaderCircle className={`${className} animate-spin text-accent`} />
}

export function Loading() {
  return (
    <div className="grid place-items-center py-24">
      <Spinner className="h-8 w-8" />
    </div>
  )
}

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  const { t } = useApp()
  return (
    <div className="card flex flex-col items-center gap-4 px-6 py-10 text-center">
      <CircleAlert className="h-10 w-10 text-red-400" />
      <p className="text-ink/90">{message}</p>
      {onRetry && (
        <button className="btn-ghost" onClick={onRetry}>
          {t('common.retry')}
        </button>
      )}
    </div>
  )
}

export function EmptyState({ icon, title, text, action }: { icon: ReactNode; title: string; text?: string; action?: ReactNode }) {
  return (
    <div className="card flex flex-col items-center gap-3 px-6 py-12 text-center">
      <div className="grid h-16 w-16 place-items-center rounded-3xl bg-accent/10 text-accent">{icon}</div>
      <h3 className="text-lg font-bold">{title}</h3>
      {text && <p className="text-sm text-muted">{text}</p>}
      {action}
    </div>
  )
}

const STATUS_STYLE: Record<BookingStatus, string> = {
  pending: 'bg-amber-400/15 text-amber-400',
  confirmed: 'bg-accent/15 text-accent',
  rejected: 'bg-red-500/15 text-red-400',
  cancelled: 'bg-line/10 text-muted',
}

export function StatusBadge({ status }: { status: BookingStatus }) {
  const { t } = useApp()
  return (
    <span className={`rounded-full px-3 py-1 text-xs font-bold ${STATUS_STYLE[status]}`}>{t(`status.${status}`)}</span>
  )
}

/** Pastdan chiqadigan oyna */
export function Sheet({ open, onClose, title, children }: { open: boolean; onClose: () => void; title?: string; children: ReactNode }) {
  useEffect(() => {
    if (!open) return
    const previous = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    return () => {
      document.body.style.overflow = previous
    }
  }, [open])

  if (!open) return null
  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-black/60 backdrop-blur-sm" onClick={onClose}>
      <div
        className="max-h-[92vh] w-full max-w-xl overflow-y-auto rounded-t-[2rem] border-t border-line/10 bg-surface px-5 pb-[max(1.5rem,env(safe-area-inset-bottom))] pt-3"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="mx-auto mb-3 h-1.5 w-12 rounded-full bg-line/20" />
        {title && (
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-xl font-extrabold">{title}</h2>
            <button onClick={onClose} className="grid h-9 w-9 place-items-center rounded-full bg-surface2" aria-label="Yopish">
              <X className="h-5 w-5" />
            </button>
          </div>
        )}
        {children}
      </div>
    </div>
  )
}

export function Segmented<T extends string>({ value, options, onChange }: { value: T; options: { value: T; label: string }[]; onChange: (value: T) => void }) {
  return (
    <div className="flex rounded-2xl border border-line/10 bg-surface p-1">
      {options.map((option) => (
        <button
          key={option.value}
          onClick={() => onChange(option.value)}
          className={`flex-1 rounded-xl px-3 py-2 text-sm font-semibold transition ${
            value === option.value ? 'bg-accent text-onaccent' : 'text-muted'
          }`}
        >
          {option.label}
        </button>
      ))}
    </div>
  )
}
