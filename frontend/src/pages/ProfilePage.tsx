import { ChevronRight, ClipboardList, Copy, Moon, ShieldCheck, Sun } from 'lucide-react'
import { useState, type FormEvent, type ReactNode } from 'react'
import { Page } from '../components/Layout'
import { EmptyState, Loading, Spinner } from '../components/ui'
import { api, canAuthenticate } from '../lib/api'
import { useApp } from '../lib/app'
import { haptic, telegramUser } from '../lib/telegram'

function MenuLink({ icon, title, hint, onClick }: { icon: ReactNode; title: string; hint: string; onClick: () => void }) {
  return (
    <button onClick={onClick} className="card flex w-full items-center gap-4 p-4 text-left transition active:scale-[0.99]">
      <div className="grid h-12 w-12 shrink-0 place-items-center rounded-2xl bg-accent/10 text-accent">{icon}</div>
      <div className="min-w-0 flex-1">
        <div className="font-bold">{title}</div>
        <div className="text-sm text-muted">{hint}</div>
      </div>
      <ChevronRight className="h-5 w-5 text-muted" />
    </button>
  )
}

export function ProfilePage() {
  const { t, me, meLoading, refreshMe, toast, push, lang, setLang, theme, toggleTheme } = useApp()
  const [phone, setPhone] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  if (!canAuthenticate) {
    return (
      <Page>
        <EmptyState icon={<ShieldCheck className="h-8 w-8" />} title={t('common.openInTelegram')} />
      </Page>
    )
  }
  if (meLoading && !me) return <Page><Loading /></Page>

  const name = me ? `${me.first_name} ${me.last_name}`.trim() : telegramUser?.first_name ?? ''
  const telegramId = me?.telegram_id ?? telegramUser?.id
  const phoneValue = phone ?? me?.phone ?? ''
  const isOwner = (me?.owned_stadiums.length ?? 0) > 0

  const copyId = async () => {
    if (!telegramId) return
    try {
      await navigator.clipboard.writeText(String(telegramId))
      haptic.success()
      toast(t('profile.copied'))
    } catch {
      toast(String(telegramId))
    }
  }

  const savePhone = async (event: FormEvent) => {
    event.preventDefault()
    setSaving(true)
    try {
      await api.updateMe({ phone: phoneValue.trim() })
      await refreshMe()
      setPhone(null)
      haptic.success()
      toast(t('common.saved'))
    } catch (e) {
      toast((e as Error).message, 'error')
    } finally {
      setSaving(false)
    }
  }

  return (
    <Page>
      <div className="mt-4 flex flex-col items-center text-center">
        <div className="grid h-24 w-24 place-items-center overflow-hidden rounded-full border-2 border-accent/40 bg-accent/10 text-3xl font-extrabold text-accent">
          {telegramUser?.photo_url ? <img src={telegramUser.photo_url} alt="" className="h-full w-full object-cover" /> : name.charAt(0).toUpperCase()}
        </div>
        <h1 className="mt-4 text-2xl font-extrabold">{name}</h1>
        {me?.username && <p className="text-muted">@{me.username}</p>}
        {telegramId && (
          <button onClick={copyId} className="mt-3 flex items-center gap-2 rounded-full bg-surface2 px-4 py-2 text-sm font-semibold">
            ID: {telegramId}
            <Copy className="h-4 w-4 text-muted" />
          </button>
        )}
      </div>

      <div className="mt-8 space-y-3">
        {me?.is_admin && (
          <MenuLink icon={<ShieldCheck className="h-6 w-6" />} title={t('profile.admin')} hint={t('profile.adminHint')} onClick={() => push({ name: 'admin' })} />
        )}
        {(isOwner || me?.is_admin) && (
          <MenuLink
            icon={<ClipboardList className="h-6 w-6" />}
            title={t('profile.owner')}
            hint={isOwner ? me!.owned_stadiums.map((s) => s.name).join(', ') : t('profile.ownerHint')}
            onClick={() => push({ name: 'owner' })}
          />
        )}
      </div>

      <form onSubmit={savePhone} className="card mt-6 p-5">
        <label className="block">
          <span className="label">{t('profile.phone')}</span>
          <div className="flex gap-2">
            <input
              value={phoneValue}
              onChange={(e) => setPhone(e.target.value)}
              type="tel"
              inputMode="tel"
              placeholder="+998 90 123 45 67"
              maxLength={32}
            />
            {phone !== null && phone !== (me?.phone ?? '') && (
              <button type="submit" className="btn-primary shrink-0 px-4" disabled={saving}>
                {saving ? <Spinner className="h-5 w-5 text-onaccent" /> : t('common.save')}
              </button>
            )}
          </div>
        </label>
      </form>

      <div className="card mt-3 divide-y divide-line/10">
        <div className="flex items-center justify-between p-4">
          <span className="font-semibold">{t('profile.language')}</span>
          <div className="flex rounded-xl bg-surface2 p-1">
            {(['uz', 'ru'] as const).map((code) => (
              <button
                key={code}
                onClick={() => setLang(code)}
                className={`rounded-lg px-3 py-1.5 text-sm font-bold ${lang === code ? 'bg-accent text-onaccent' : 'text-muted'}`}
              >
                {code === 'uz' ? "O'zbek" : 'Русский'}
              </button>
            ))}
          </div>
        </div>
        <button onClick={toggleTheme} className="flex w-full items-center justify-between p-4">
          <span className="font-semibold">{t('profile.theme')}</span>
          <span className="flex items-center gap-2 text-muted">
            {theme === 'dark' ? <Moon className="h-4 w-4" /> : <Sun className="h-4 w-4" />}
            {theme === 'dark' ? t('profile.dark') : t('profile.light')}
          </span>
        </button>
      </div>
    </Page>
  )
}
