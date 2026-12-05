import { Clock, Goal, MapPin } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { Page, PageTitle } from '../components/Layout'
import { PhotoCarousel } from '../components/Photos'
import { EmptyState, ErrorState, Loading } from '../components/ui'
import { api } from '../lib/api'
import { useApp } from '../lib/app'
import { hourLabel, money } from '../lib/format'
import { haptic } from '../lib/telegram'
import type { Stadium } from '../lib/types'

export function PriceBadge({ price }: { price: number }) {
  const { t } = useApp()
  return (
    <div className="absolute right-3 top-3 rounded-2xl border border-white/10 bg-black/70 px-4 py-2.5 text-white backdrop-blur-md">
      <span className="text-lg font-extrabold">{money(price)}</span>{' '}
      <span className="text-[11px] font-bold uppercase tracking-wide text-white/70">{t('common.perHour')}</span>
    </div>
  )
}

function StadiumCard({ stadium }: { stadium: Stadium }) {
  const { push, t } = useApp()
  return (
    <article className="card overflow-hidden">
      <button className="block w-full text-left" onClick={() => push({ name: 'stadium', id: stadium.id })}>
        <PhotoCarousel photos={stadium.photos} overlay={<PriceBadge price={stadium.price_per_hour} />} />
      </button>
      <div className="p-5">
        <button className="block w-full text-left" onClick={() => push({ name: 'stadium', id: stadium.id })}>
          <h2 className="text-xl font-extrabold text-accent">{stadium.name} ⚽</h2>
          <p className="mt-2 flex items-center gap-2 text-ink/90">
            <MapPin className="h-4 w-4 shrink-0 text-accent" />
            <span className="truncate">{stadium.address}</span>
          </p>
        </button>
        <div className="my-4 h-px bg-line/10" />
        <div className="flex items-center justify-between gap-3">
          <span className="flex items-center gap-2 rounded-full bg-surface2 px-3.5 py-2 text-sm font-semibold">
            <Clock className="h-4 w-4 text-accent" />
            {hourLabel(stadium.open_hour)} – {hourLabel(stadium.close_hour)}
          </span>
          <button
            className="btn-primary px-5 py-2.5 text-sm"
            onClick={() => {
              haptic.tap()
              push({ name: 'book', id: stadium.id })
            }}
          >
            {t('common.book')}
          </button>
        </div>
      </div>
    </article>
  )
}

export function HomePage() {
  const { t } = useApp()
  const [stadiums, setStadiums] = useState<Stadium[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(() => {
    setError(null)
    api.stadiums().then(setStadiums).catch((e: Error) => setError(e.message))
  }, [])

  useEffect(load, [load])

  return (
    <Page>
      <PageTitle title={t('home.title')} subtitle={t('home.subtitle')} />
      {error ? (
        <ErrorState message={error} onRetry={load} />
      ) : !stadiums ? (
        <Loading />
      ) : stadiums.length === 0 ? (
        <EmptyState icon={<Goal className="h-8 w-8" />} title={t('home.empty')} />
      ) : (
        <div className="space-y-5">
          {stadiums.map((stadium) => (
            <StadiumCard key={stadium.id} stadium={stadium} />
          ))}
        </div>
      )}
    </Page>
  )
}
