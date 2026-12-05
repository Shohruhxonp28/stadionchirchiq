import { ArrowDownLeft, ArrowUpRight, CalendarCheck, Crown, Gift, Medal, Sparkles, Trophy } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { Page } from '../components/Layout'
import { EmptyState, ErrorState, Loading } from '../components/ui'
import { api, canAuthenticate } from '../lib/api'
import { useApp } from '../lib/app'
import { money } from '../lib/format'
import type { BonusLevel, BonusSummary } from '../lib/types'

const LEVEL_STYLE: Record<BonusLevel['code'], { ring: string; text: string; bg: string; icon: typeof Medal }> = {
  bronze: { ring: 'from-amber-700 to-orange-400', text: 'text-orange-400', bg: 'bg-orange-400/10', icon: Medal },
  silver: { ring: 'from-slate-400 to-slate-200', text: 'text-slate-300', bg: 'bg-slate-300/10', icon: Medal },
  gold: { ring: 'from-yellow-500 to-amber-300', text: 'text-yellow-400', bg: 'bg-yellow-400/10', icon: Trophy },
  platinum: { ring: 'from-cyan-400 to-violet-400', text: 'text-cyan-300', bg: 'bg-cyan-300/10', icon: Crown },
}

function formatDateTime(value: string, lang: string) {
  return new Date(value).toLocaleDateString(lang === 'ru' ? 'ru-RU' : 'uz-UZ', { day: '2-digit', month: '2-digit', year: 'numeric' })
}

export function BonusPage() {
  const { t, lang, switchTab } = useApp()
  const [data, setData] = useState<BonusSummary | null>(null)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(() => {
    if (!canAuthenticate) return
    setError(null)
    api.bonus().then(setData).catch((e: Error) => setError(e.message))
  }, [])
  useEffect(load, [load])

  if (!canAuthenticate) {
    return <Page><EmptyState icon={<Gift className="h-8 w-8" />} title={t('common.openInTelegram')} /></Page>
  }
  if (error) return <Page><ErrorState message={error} onRetry={load} /></Page>
  if (!data) return <Page><Loading /></Page>
  if (!data.enabled) return <Page><EmptyState icon={<Gift className="h-8 w-8" />} title={t('bonus.disabled')} /></Page>

  const style = LEVEL_STYLE[data.level.code]
  const LevelIcon = style.icon
  const next = data.next_level
  const progress = next ? Math.min(100, ((data.hours_played - data.level.hours) / (next.hours - data.level.hours)) * 100) : 100

  return (
    <Page>
      {/* Balans kartasi */}
      <section className="relative mt-2 overflow-hidden rounded-[2rem] bg-gradient-to-br from-emerald-500 via-emerald-700 to-emerald-950 p-6 text-white shadow-2xl">
        <Sparkles className="absolute -right-4 -top-4 h-32 w-32 text-white/10" strokeWidth={1} />
        <div className="text-sm font-semibold text-white/75">{t('bonus.balance')}</div>
        <div className="mt-1 flex items-baseline gap-2">
          <span className="text-5xl font-extrabold tracking-tight">{money(data.balance)}</span>
          <span className="text-lg font-bold text-white/75">{t('common.currency')}</span>
        </div>
        <div className="mt-5 flex items-center gap-3">
          <span className={`flex items-center gap-1.5 rounded-full bg-gradient-to-r ${style.ring} px-3 py-1.5 text-sm font-extrabold text-black/80`}>
            <LevelIcon className="h-4 w-4" />
            {data.level.name[lang]}
          </span>
          <span className="text-sm font-semibold text-white/85">
            {data.level.percent}% {t('bonus.cashback')}
          </span>
        </div>
      </section>

      {/* Keyingi daraja */}
      <section className="card mt-4 p-5">
        <div className="flex items-center justify-between text-sm">
          <span className="text-muted">{t('bonus.played')}</span>
          <span className="font-extrabold">{data.hours_played}</span>
        </div>
        <div className="mt-3 h-3 overflow-hidden rounded-full bg-surface2">
          <div className={`h-full rounded-full bg-gradient-to-r ${style.ring} transition-all`} style={{ width: `${Math.max(progress, 4)}%` }} />
        </div>
        <p className="mt-3 text-sm font-semibold">
          {next ? t('bonus.toNext', { level: next.name[lang], hours: next.hours_left ?? 0 }) : t('bonus.maxLevel')}
        </p>
      </section>

      {/* Qanday ishlaydi */}
      <h2 className="mb-3 mt-8 text-xl font-extrabold">{t('bonus.howTitle')}</h2>
      <div className="card divide-y divide-line/10">
        {[
          { icon: CalendarCheck, text: t('bonus.how1') },
          { icon: ArrowDownLeft, text: t('bonus.how2', { percent: data.level.percent }) },
          { icon: Gift, text: t('bonus.how3', { max: data.max_redeem_percent }) },
          { icon: Trophy, text: t('bonus.howLevels') },
        ].map(({ icon: Icon, text }, i) => (
          <div key={i} className="flex items-center gap-4 p-4">
            <div className="grid h-10 w-10 shrink-0 place-items-center rounded-2xl bg-accent/10 text-accent">
              <Icon className="h-5 w-5" />
            </div>
            <p className="text-sm font-medium leading-snug">{text}</p>
          </div>
        ))}
      </div>

      {/* Darajalar */}
      <h2 className="mb-3 mt-8 text-xl font-extrabold">{t('bonus.levels')}</h2>
      <div className="grid grid-cols-2 gap-3">
        {data.levels.map((level) => {
          const s = LEVEL_STYLE[level.code]
          const Icon = s.icon
          const current = level.code === data.level.code
          return (
            <div key={level.code} className={`card relative p-4 ${current ? 'border-accent/60 ring-1 ring-accent/40' : ''}`}>
              <div className={`grid h-10 w-10 place-items-center rounded-2xl ${s.bg} ${s.text}`}>
                <Icon className="h-5 w-5" />
              </div>
              <div className="mt-3 font-extrabold">{level.name[lang]}</div>
              <div className="text-xs text-muted">{t('bonus.from', { hours: level.hours })}</div>
              <div className={`mt-2 text-2xl font-extrabold ${s.text}`}>{level.percent}%</div>
              {current && <span className="absolute right-3 top-3 h-2.5 w-2.5 rounded-full bg-accent shadow-[0_0_12px_rgb(var(--accent))]" />}
            </div>
          )
        })}
      </div>

      {/* Tarix */}
      <h2 className="mb-3 mt-8 text-xl font-extrabold">{t('bonus.history')}</h2>
      {data.history.length === 0 ? (
        <div className="card flex flex-col items-center gap-4 p-6 text-center">
          <p className="text-sm text-muted">{t('bonus.historyEmpty')}</p>
          <button className="btn-primary" onClick={() => switchTab('home')}>{t('bonus.cta')}</button>
        </div>
      ) : (
        <div className="card divide-y divide-line/10">
          {data.history.map((item) => {
            const plus = item.amount > 0
            return (
              <div key={item.id} className="flex items-center gap-3 p-4">
                <div className={`grid h-10 w-10 shrink-0 place-items-center rounded-2xl ${plus ? 'bg-accent/10 text-accent' : 'bg-red-500/10 text-red-400'}`}>
                  {plus ? <ArrowDownLeft className="h-5 w-5" /> : <ArrowUpRight className="h-5 w-5" />}
                </div>
                <div className="min-w-0 flex-1">
                  <div className="truncate font-bold">{t(`bonus.kind.${item.kind}`)}</div>
                  <div className="truncate text-xs text-muted">
                    {formatDateTime(item.created_at, lang)}
                    {item.stadium ? ` · ${item.stadium}` : item.note ? ` · ${item.note}` : ''}
                  </div>
                </div>
                <div className={`shrink-0 font-extrabold ${plus ? 'text-accent' : 'text-red-400'}`}>
                  {plus ? '+' : '−'}{money(Math.abs(item.amount))}
                </div>
              </div>
            )
          })}
        </div>
      )}
    </Page>
  )
}
