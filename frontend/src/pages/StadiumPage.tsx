import { Clock, ExternalLink, MapPin, Phone, Scan, Sprout, Warehouse } from 'lucide-react'
import { useCallback, useEffect, useState, type ReactNode } from 'react'
import { Page } from '../components/Layout'
import { PhotoGallery } from '../components/Photos'
import { ErrorState, Loading } from '../components/ui'
import { api } from '../lib/api'
import { useApp } from '../lib/app'
import { hourLabel, money, prettyPhone, telHref, yandexMapEmbed, yandexMapLink } from '../lib/format'
import { haptic, openLink } from '../lib/telegram'
import type { Stadium } from '../lib/types'

function Feature({ icon, value, label }: { icon: ReactNode; value: string; label: string }) {
  return (
    <div className="flex flex-col items-center gap-2 text-center">
      <div className="grid h-14 w-14 place-items-center rounded-2xl bg-surface2 text-accent">{icon}</div>
      <div>
        <div className="font-bold">{value}</div>
        <div className="text-sm text-muted">{label}</div>
      </div>
    </div>
  )
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="mt-8">
      <h2 className="mb-3 text-xl font-extrabold">{title}</h2>
      {children}
    </section>
  )
}

export function StadiumPage({ id }: { id: number }) {
  const { t, push } = useApp()
  const [stadium, setStadium] = useState<Stadium | null>(null)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(() => {
    setError(null)
    api.stadium(id).then(setStadium).catch((e: Error) => setError(e.message))
  }, [id])
  useEffect(load, [load])

  if (error) return <Page><ErrorState message={error} onRetry={load} /></Page>
  if (!stadium) return <Page><Loading /></Page>

  const hasMap = stadium.latitude !== null && stadium.longitude !== null
  const phones = [stadium.phone, stadium.phone2].filter(Boolean)

  return (
    <Page>
      <PhotoGallery photos={stadium.photos} />

      <h1 className="mt-6 text-3xl font-extrabold leading-tight tracking-tight">{stadium.name}</h1>
      <p className="mt-3 flex items-start gap-2 text-lg text-ink/90">
        <MapPin className="mt-1 h-5 w-5 shrink-0 text-accent" />
        {stadium.address}
      </p>

      <div className="mt-6 flex items-center justify-between rounded-3xl bg-surface p-4">
        <div className="flex items-center gap-3">
          <Clock className="h-5 w-5 text-accent" />
          <div>
            <div className="text-sm text-muted">{t('stadium.hours')}</div>
            <div className="font-bold">{hourLabel(stadium.open_hour)} – {hourLabel(stadium.close_hour)}</div>
          </div>
        </div>
        <div className="text-right">
          <div className="text-xl font-extrabold text-accent">{money(stadium.price_per_hour)}</div>
          <div className="text-sm text-muted">{t('common.currency')} / {t('common.perHour')}</div>
        </div>
      </div>

      <div className="mt-6 grid grid-cols-3 gap-2">
        <Feature icon={<Scan className="h-6 w-6" />} value={stadium.size || '—'} label={t('stadium.size')} />
        <Feature icon={<Warehouse className="h-6 w-6" />} value={t(`stadium.roof.${stadium.roof}`)} label={t('stadium.roof')} />
        <Feature icon={<Sprout className="h-6 w-6" />} value={t(`stadium.surface.${stadium.surface}`)} label={t('stadium.surface')} />
      </div>

      {stadium.description && (
        <Section title={t('stadium.about')}>
          <p className="whitespace-pre-line text-lg leading-relaxed text-ink/90">{stadium.description}</p>
        </Section>
      )}

      {hasMap && (
        <Section title={t('stadium.map')}>
          <div className="overflow-hidden rounded-3xl border border-line/10">
            <iframe
              title="map"
              src={yandexMapEmbed(stadium.latitude!, stadium.longitude!)}
              className="block aspect-[4/3] w-full"
              loading="lazy"
            />
          </div>
          <button
            onClick={() => openLink(yandexMapLink(stadium.latitude!, stadium.longitude!))}
            className="mt-3 flex items-center gap-2 font-semibold text-accent"
          >
            <ExternalLink className="h-4 w-4" />
            {t('stadium.openMap')}
          </button>
          <p className="mt-3 flex items-center gap-2 text-ink/90">
            <MapPin className="h-4 w-4 shrink-0 text-accent" />
            {stadium.address}
          </p>
        </Section>
      )}

      <div className="mt-8 rounded-3xl border border-accent/15 bg-accent/[0.06] p-6">
        <div className="text-lg font-semibold text-ink/90">{t('stadium.contact')}</div>
        <div className="mt-3 space-y-2">
          {phones.map((phone) => (
            <a key={phone} href={telHref(phone)} className="flex items-center gap-3 text-2xl font-extrabold">
              <Phone className="h-6 w-6 text-accent" />
              {prettyPhone(phone)}
            </a>
          ))}
        </div>
        <button
          className="btn-primary mt-6 w-full py-4 text-lg"
          onClick={() => {
            haptic.tap()
            push({ name: 'book', id: stadium.id })
          }}
        >
          {t('common.book')}
        </button>
      </div>
    </Page>
  )
}
