import { CircleCheck, CircleAlert, Clock, ImagePlus, MapPin, Plus, Star, Trash2, UserRound } from 'lucide-react'
import { useCallback, useEffect, useMemo, useRef, useState, type FormEvent, type ReactNode } from 'react'
import { Page, PageTitle } from '../components/Layout'
import { EmptyState, ErrorState, Loading, Spinner } from '../components/ui'
import { api, type StadiumInput } from '../lib/api'
import { useApp } from '../lib/app'
import { hourLabel, money, parseCoordinates } from '../lib/format'
import { confirmDialog, haptic } from '../lib/telegram'
import type { AdminStadium, Roof, Surface } from '../lib/types'

// Admin bo'limi faqat platforma adminlari uchun, shuning uchun matnlar o'zbek tilida.

function OwnerBadge({ stadium }: { stadium: AdminStadium }) {
  if (!stadium.owner_telegram_id) {
    return <span className="rounded-full bg-amber-400/15 px-3 py-1 text-xs font-bold text-amber-400">Ega biriktirilmagan</span>
  }
  if (!stadium.owner?.known) {
    return <span className="rounded-full bg-red-500/15 px-3 py-1 text-xs font-bold text-red-400">Ega botga /start bosmagan</span>
  }
  return <span className="rounded-full bg-accent/15 px-3 py-1 text-xs font-bold text-accent">Ega ulangan</span>
}

export function AdminPage() {
  const { push, me } = useApp()
  const [stadiums, setStadiums] = useState<AdminStadium[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(() => {
    setError(null)
    api.adminStadiums().then(setStadiums).catch((e: Error) => setError(e.message))
  }, [])
  useEffect(load, [load])

  if (me && !me.is_admin) return <Page><ErrorState message="Bu bo'lim faqat adminlar uchun." /></Page>

  return (
    <Page>
      <PageTitle title="Admin panel" subtitle="Stadionlar va ularning egalari" />
      <button className="btn-primary mb-5 w-full py-4" onClick={() => push({ name: 'adminEdit' })}>
        <Plus className="h-5 w-5" /> Yangi stadion qo'shish
      </button>
      {error ? (
        <ErrorState message={error} onRetry={load} />
      ) : !stadiums ? (
        <Loading />
      ) : stadiums.length === 0 ? (
        <EmptyState icon={<MapPin className="h-8 w-8" />} title="Hali stadion yo'q" text="Birinchi stadionni qo'shing" />
      ) : (
        <div className="space-y-3">
          {stadiums.map((stadium) => (
            <button
              key={stadium.id}
              onClick={() => push({ name: 'adminEdit', id: stadium.id })}
              className={`card flex w-full gap-4 p-3 text-left ${stadium.is_active ? '' : 'opacity-60'}`}
            >
              {stadium.photos[0] ? (
                <img src={stadium.photos[0].url} alt="" className="h-20 w-24 shrink-0 rounded-2xl object-cover" />
              ) : (
                <div className="grid h-20 w-24 shrink-0 place-items-center rounded-2xl bg-surface2 text-muted">
                  <ImagePlus className="h-6 w-6" />
                </div>
              )}
              <div className="min-w-0 flex-1 py-0.5">
                <div className="truncate font-extrabold">{stadium.name}</div>
                <div className="mt-0.5 flex items-center gap-1.5 text-xs text-muted">
                  <Clock className="h-3.5 w-3.5" /> {hourLabel(stadium.open_hour)} – {hourLabel(stadium.close_hour)} · {money(stadium.price_per_hour)} so'm
                </div>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {!stadium.is_active && <span className="rounded-full bg-line/10 px-3 py-1 text-xs font-bold text-muted">Yashirin</span>}
                  <OwnerBadge stadium={stadium} />
                </div>
              </div>
            </button>
          ))}
        </div>
      )}
    </Page>
  )
}

/* ---------------------------- Stadion formasi ---------------------------- */

interface FormState {
  name: string
  address: string
  description: string
  price_per_hour: string
  open_hour: string
  close_hour: string
  size: string
  roof: Roof
  surface: Surface
  phone: string
  phone2: string
  coordinates: string
  owner_telegram_id: string
  owner_name: string
  is_active: boolean
  sort_order: string
}

const EMPTY: FormState = {
  name: '', address: '', description: '', price_per_hour: '', open_hour: '8', close_hour: '24',
  size: '', roof: 'open', surface: 'artificial', phone: '+998 ', phone2: '', coordinates: '',
  owner_telegram_id: '', owner_name: '', is_active: true, sort_order: '0',
}

function toForm(s: AdminStadium): FormState {
  return {
    name: s.name, address: s.address, description: s.description, price_per_hour: String(s.price_per_hour),
    open_hour: String(s.open_hour), close_hour: String(s.close_hour), size: s.size, roof: s.roof, surface: s.surface,
    phone: s.phone, phone2: s.phone2,
    coordinates: s.latitude && s.longitude ? `${Number(s.latitude)}, ${Number(s.longitude)}` : '',
    owner_telegram_id: s.owner_telegram_id ? String(s.owner_telegram_id) : '', owner_name: s.owner_name,
    is_active: s.is_active, sort_order: String(s.sort_order),
  }
}

function Field({ label, hint, children }: { label: string; hint?: ReactNode; children: ReactNode }) {
  return (
    <label className="block">
      <span className="label">{label}</span>
      {children}
      {hint && <span className="mt-1.5 block text-xs leading-relaxed text-muted">{hint}</span>}
    </label>
  )
}

function Choice<T extends string>({ value, options, onChange }: { value: T; options: [T, string][]; onChange: (v: T) => void }) {
  return (
    <div className="flex rounded-2xl bg-surface2 p-1">
      {options.map(([key, label]) => (
        <button
          key={key}
          type="button"
          onClick={() => onChange(key)}
          className={`flex-1 rounded-xl py-2.5 text-sm font-semibold ${value === key ? 'bg-accent text-onaccent' : 'text-muted'}`}
        >
          {label}
        </button>
      ))}
    </div>
  )
}

const HOURS = Array.from({ length: 25 }, (_, i) => i)

export function AdminStadiumForm({ id }: { id?: number }) {
  const { toast, replace, back } = useApp()
  const [stadium, setStadium] = useState<AdminStadium | null>(null)
  const [form, setForm] = useState<FormState>(EMPTY)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [pendingFiles, setPendingFiles] = useState<File[]>([])
  const fileInput = useRef<HTMLInputElement>(null)

  useEffect(() => {
    if (!id) return
    api
      .adminStadium(id)
      .then((data) => {
        setStadium(data)
        setForm(toForm(data))
      })
      .catch((e: Error) => setLoadError(e.message))
  }, [id])

  const previews = useMemo(() => pendingFiles.map((file) => URL.createObjectURL(file)), [pendingFiles])
  useEffect(() => () => previews.forEach((url) => URL.revokeObjectURL(url)), [previews])

  const set = <K extends keyof FormState>(key: K, value: FormState[K]) => setForm((f) => ({ ...f, [key]: value }))
  const coords = parseCoordinates(form.coordinates)
  const coordsInvalid = form.coordinates.trim() !== '' && !coords

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    if (coordsInvalid) {
      toast("Koordinatalarni to'g'ri kiriting", 'error')
      return
    }
    const ownerId = form.owner_telegram_id.trim()
    if (ownerId && !/^\d{4,15}$/.test(ownerId)) {
      toast("Telegram ID faqat raqamlardan iborat bo'lishi kerak", 'error')
      return
    }
    const payload: StadiumInput = {
      name: form.name.trim(),
      address: form.address.trim(),
      description: form.description.trim(),
      price_per_hour: Number(form.price_per_hour.replace(/\s/g, '')) || 0,
      open_hour: Number(form.open_hour),
      close_hour: Number(form.close_hour),
      size: form.size.trim(),
      roof: form.roof,
      surface: form.surface,
      phone: form.phone.trim(),
      phone2: form.phone2.trim(),
      latitude: coords ? coords.lat.toFixed(6) : null,
      longitude: coords ? coords.lng.toFixed(6) : null,
      owner_telegram_id: ownerId ? Number(ownerId) : null,
      owner_name: form.owner_name.trim(),
      is_active: form.is_active,
      sort_order: Number(form.sort_order) || 0,
    }

    setSaving(true)
    try {
      let saved = id ? await api.adminUpdate(id, payload) : await api.adminCreate(payload)
      if (!id && pendingFiles.length) {
        saved = await api.adminUploadPhotos(saved.id, pendingFiles)
        setPendingFiles([])
      }
      setStadium(saved)
      setForm(toForm(saved))
      haptic.success()
      if (saved.owner_notified === true) toast('Saqlandi. Egaga bot orqali xabar yuborildi ✅')
      else if (saved.owner_notified === false) toast("Saqlandi, lekin egaga xabar bormadi — u botga /start bosishi kerak", 'error')
      else toast('Saqlandi')
      if (!id) replace({ name: 'adminEdit', id: saved.id })
    } catch (e) {
      haptic.error()
      toast((e as Error).message, 'error')
    } finally {
      setSaving(false)
    }
  }

  const addFiles = async (files: FileList | null) => {
    if (!files?.length) return
    const list = Array.from(files)
    if (fileInput.current) fileInput.current.value = ''
    if (!id) {
      setPendingFiles((current) => [...current, ...list])
      return
    }
    setUploading(true)
    try {
      setStadium(await api.adminUploadPhotos(id, list))
      haptic.success()
    } catch (e) {
      toast((e as Error).message, 'error')
    } finally {
      setUploading(false)
    }
  }

  const photoAction = async (action: () => Promise<AdminStadium>) => {
    setUploading(true)
    try {
      setStadium(await action())
    } catch (e) {
      toast((e as Error).message, 'error')
    } finally {
      setUploading(false)
    }
  }

  const remove = async () => {
    if (!id || !stadium) return
    if (!(await confirmDialog(`"${stadium.name}" butunlay o'chirilsinmi? Uning barcha bronlari ham o'chadi.`))) return
    try {
      await api.adminDelete(id)
      toast("O'chirildi")
      back()
    } catch (e) {
      toast((e as Error).message, 'error')
    }
  }

  if (loadError) return <Page><ErrorState message={loadError} /></Page>
  if (id && !stadium) return <Page><Loading /></Page>

  return (
    <Page>
      <PageTitle title={id ? 'Stadionni tahrirlash' : 'Yangi stadion'} />

      {/* Rasmlar */}
      <section className="card p-4">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="font-extrabold">Rasmlar</h2>
          {uploading && <Spinner className="h-5 w-5" />}
        </div>
        <div className="grid grid-cols-3 gap-2">
          {stadium?.photos.map((photo, i) => (
            <div key={photo.id} className="relative aspect-square overflow-hidden rounded-2xl">
              <img src={photo.url} alt="" className="h-full w-full object-cover" />
              {i === 0 ? (
                <span className="absolute left-1.5 top-1.5 rounded-full bg-accent px-2 py-0.5 text-[10px] font-bold text-onaccent">Asosiy</span>
              ) : (
                <button
                  type="button"
                  onClick={() => photoAction(() => api.adminCoverPhoto(photo.id))}
                  className="absolute left-1.5 top-1.5 grid h-7 w-7 place-items-center rounded-full bg-black/60 text-white"
                  aria-label="Asosiy qilish"
                >
                  <Star className="h-3.5 w-3.5" />
                </button>
              )}
              <button
                type="button"
                onClick={async () => {
                  if (await confirmDialog("Rasm o'chirilsinmi?")) void photoAction(() => api.adminDeletePhoto(photo.id))
                }}
                className="absolute right-1.5 top-1.5 grid h-7 w-7 place-items-center rounded-full bg-black/60 text-red-300"
                aria-label="O'chirish"
              >
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            </div>
          ))}
          {previews.map((url, i) => (
            <div key={url} className="relative aspect-square overflow-hidden rounded-2xl">
              <img src={url} alt="" className="h-full w-full object-cover opacity-80" />
              <button
                type="button"
                onClick={() => setPendingFiles((files) => files.filter((_, j) => j !== i))}
                className="absolute right-1.5 top-1.5 grid h-7 w-7 place-items-center rounded-full bg-black/60 text-red-300"
                aria-label="Olib tashlash"
              >
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            </div>
          ))}
          <button
            type="button"
            onClick={() => fileInput.current?.click()}
            disabled={uploading}
            className="grid aspect-square place-items-center rounded-2xl border-2 border-dashed border-line/20 text-muted"
          >
            <span className="flex flex-col items-center gap-1 text-xs font-semibold">
              <ImagePlus className="h-6 w-6" /> Qo'shish
            </span>
          </button>
        </div>
        {!id && pendingFiles.length > 0 && <p className="mt-2 text-xs text-muted">Rasmlar stadion saqlanganda yuklanadi.</p>}
        <input ref={fileInput} type="file" accept="image/*" multiple hidden onChange={(e) => addFiles(e.target.files)} />
      </section>

      <form onSubmit={submit} className="mt-4 space-y-4">
        <section className="card space-y-4 p-4">
          <h2 className="font-extrabold">Asosiy ma'lumotlar</h2>
          <Field label="Nomi">
            <input value={form.name} onChange={(e) => set('name', e.target.value)} required maxLength={128} placeholder="Chirchiq Arena" />
          </Field>
          <Field label="Manzil">
            <input value={form.address} onChange={(e) => set('address', e.target.value)} required maxLength={255} placeholder="Chirchiq sh., Amir Temur ko'chasi 12" />
          </Field>
          <Field label="Maydon haqida">
            <textarea value={form.description} onChange={(e) => set('description', e.target.value)} rows={4} placeholder="Yoritish, kiyinish xonasi, dush, avtoturargoh..." />
          </Field>
          <Field label="1 soat narxi (so'm)">
            <input value={form.price_per_hour} onChange={(e) => set('price_per_hour', e.target.value)} required inputMode="numeric" placeholder="220000" />
          </Field>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Ochilish">
              <select value={form.open_hour} onChange={(e) => set('open_hour', e.target.value)}>
                {HOURS.slice(0, 24).map((h) => <option key={h} value={h}>{hourLabel(h)}</option>)}
              </select>
            </Field>
            <Field label="Yopilish">
              <select value={form.close_hour} onChange={(e) => set('close_hour', e.target.value)}>
                {HOURS.slice(1).map((h) => <option key={h} value={h}>{hourLabel(h)}</option>)}
              </select>
            </Field>
          </div>
        </section>

        <section className="card space-y-4 p-4">
          <h2 className="font-extrabold">Xususiyatlari</h2>
          <Field label="O'lchami">
            <input value={form.size} onChange={(e) => set('size', e.target.value)} maxLength={32} placeholder="6x6, 40x20 ..." />
          </Field>
          <Field label="Tomi">
            <Choice value={form.roof} onChange={(v) => set('roof', v)} options={[['open', 'Ochiq'], ['covered', 'Yopiq']]} />
          </Field>
          <Field label="Chim turi">
            <Choice value={form.surface} onChange={(v) => set('surface', v)} options={[['artificial', "Sun'iy"], ['natural', 'Tabiiy']]} />
          </Field>
        </section>

        <section className="card space-y-4 p-4">
          <h2 className="font-extrabold">Bog'lanish va xarita</h2>
          <Field label="Telefon">
            <input value={form.phone} onChange={(e) => set('phone', e.target.value)} required type="tel" inputMode="tel" maxLength={32} />
          </Field>
          <Field label="Qo'shimcha telefon (ixtiyoriy)">
            <input value={form.phone2} onChange={(e) => set('phone2', e.target.value)} type="tel" inputMode="tel" maxLength={32} />
          </Field>
          <Field
            label="Xaritadagi joylashuv (ixtiyoriy)"
            hint={
              coordsInvalid ? (
                <span className="text-red-400">Tushunarsiz format. Masalan: 41.4689, 69.5822</span>
              ) : coords ? (
                <span className="text-accent">✓ {coords.lat.toFixed(5)}, {coords.lng.toFixed(5)}</span>
              ) : (
                "Koordinata (41.4689, 69.5822) yoki Yandex/Google xarita havolasini qo'ying"
              )
            }
          >
            <input value={form.coordinates} onChange={(e) => set('coordinates', e.target.value)} placeholder="41.4689, 69.5822" />
          </Field>
        </section>

        <section className="card space-y-4 p-4">
          <h2 className="flex items-center gap-2 font-extrabold">
            <UserRound className="h-5 w-5 text-accent" /> Stadion egasi
          </h2>
          <Field
            label="Egasining Telegram ID'si"
            hint="Ega avval botga /start bosib, /myid buyrug'i orqali ID'sini bilib oladi va sizga yuboradi. Bron so'rovlari shu ID'ga keladi. Bo'sh qolsa — so'rovlar adminlarga keladi."
          >
            <input value={form.owner_telegram_id} onChange={(e) => set('owner_telegram_id', e.target.value.replace(/\D/g, ''))} inputMode="numeric" placeholder="123456789" />
          </Field>
          {stadium?.owner_telegram_id && String(stadium.owner_telegram_id) === form.owner_telegram_id && (
            <div className={`flex items-start gap-2 rounded-2xl p-3 text-sm ${stadium.owner?.known ? 'bg-accent/10 text-accent' : 'bg-red-500/10 text-red-400'}`}>
              {stadium.owner?.known ? <CircleCheck className="mt-0.5 h-4 w-4 shrink-0" /> : <CircleAlert className="mt-0.5 h-4 w-4 shrink-0" />}
              <span>
                {stadium.owner?.known
                  ? `Ulangan: ${stadium.owner.full_name}${stadium.owner.username ? ` (@${stadium.owner.username})` : ''}`
                  : "Bu ID egasi hali botga /start bosmagan — xabarlar unga bormaydi."}
              </span>
            </div>
          )}
          <Field label="Egasining ismi (ixtiyoriy)">
            <input value={form.owner_name} onChange={(e) => set('owner_name', e.target.value)} maxLength={128} />
          </Field>
        </section>

        <section className="card space-y-4 p-4">
          <label className="flex items-center justify-between gap-3">
            <span>
              <span className="block font-bold">Ilovada ko'rinsin</span>
              <span className="text-xs text-muted">O'chirilsa, mijozlar bu stadionni ko'rmaydi</span>
            </span>
            <input type="checkbox" checked={form.is_active} onChange={(e) => set('is_active', e.target.checked)} className="h-6 w-6 accent-[rgb(var(--accent))]" />
          </label>
          <Field label="Tartib raqami" hint="Kichik raqamlilar ro'yxatda birinchi chiqadi">
            <input value={form.sort_order} onChange={(e) => set('sort_order', e.target.value.replace(/[^\d-]/g, ''))} inputMode="numeric" />
          </Field>
        </section>

        <button type="submit" className="btn-primary w-full py-4 text-lg" disabled={saving}>
          {saving ? <Spinner className="h-5 w-5 text-onaccent" /> : id ? 'Saqlash' : "Stadionni qo'shish"}
        </button>
        {id && (
          <button type="button" onClick={remove} className="btn-ghost w-full text-red-400">
            <Trash2 className="h-4 w-4" /> Stadionni o'chirish
          </button>
        )}
      </form>
    </Page>
  )
}
