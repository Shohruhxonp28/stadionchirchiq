import { Goal } from 'lucide-react'
import { useRef, useState, type ReactNode } from 'react'
import type { Photo } from '../lib/types'

function Placeholder({ className }: { className: string }) {
  return (
    <div className={`${className} grid place-items-center bg-gradient-to-br from-emerald-700 via-emerald-900 to-neutral-900`}>
      <Goal className="h-14 w-14 text-white/40" strokeWidth={1.4} />
    </div>
  )
}

function useSnapIndex() {
  const ref = useRef<HTMLDivElement>(null)
  const [index, setIndex] = useState(0)
  const onScroll = () => {
    const el = ref.current
    if (!el) return
    setIndex(Math.round(el.scrollLeft / el.clientWidth))
  }
  const scrollTo = (i: number) => {
    const el = ref.current
    if (el) el.scrollTo({ left: i * el.clientWidth, behavior: 'smooth' })
  }
  return { ref, index, onScroll, scrollTo }
}

/** Kartadagi suriladigan rasmlar (nuqtali indikator bilan) */
export function PhotoCarousel({ photos, overlay, className = 'aspect-[16/10]' }: { photos: Photo[]; overlay?: ReactNode; className?: string }) {
  const { ref, index, onScroll } = useSnapIndex()
  return (
    <div className={`relative overflow-hidden ${className}`}>
      {photos.length === 0 ? (
        <Placeholder className="h-full w-full" />
      ) : (
        <div ref={ref} onScroll={onScroll} className="no-scrollbar flex h-full snap-x snap-mandatory overflow-x-auto">
          {photos.map((photo, i) => (
            <img
              key={photo.id}
              src={photo.url}
              alt=""
              loading={i === 0 ? 'eager' : 'lazy'}
              className="h-full w-full shrink-0 snap-center object-cover"
              draggable={false}
            />
          ))}
        </div>
      )}
      {overlay}
      {photos.length > 1 && (
        <div className="pointer-events-none absolute inset-x-0 bottom-3 flex justify-center gap-1.5">
          {photos.map((photo, i) => (
            <span key={photo.id} className={`h-1.5 rounded-full transition-all ${i === index ? 'w-5 bg-white' : 'w-1.5 bg-white/50'}`} />
          ))}
        </div>
      )}
    </div>
  )
}

/** Stadion sahifasidagi katta rasm + pastdagi kichik rasmlar */
export function PhotoGallery({ photos }: { photos: Photo[] }) {
  const { ref, index, onScroll, scrollTo } = useSnapIndex()
  if (photos.length === 0) return <Placeholder className="aspect-[4/3] w-full rounded-3xl" />

  return (
    <div>
      <div ref={ref} onScroll={onScroll} className="no-scrollbar flex aspect-[4/3] snap-x snap-mandatory overflow-x-auto rounded-3xl">
        {photos.map((photo) => (
          <img key={photo.id} src={photo.url} alt="" className="h-full w-full shrink-0 snap-center object-cover" draggable={false} />
        ))}
      </div>
      {photos.length > 1 && (
        <div className="no-scrollbar mt-3 flex gap-3 overflow-x-auto pb-1">
          {photos.map((photo, i) => (
            <button
              key={photo.id}
              onClick={() => scrollTo(i)}
              className={`h-20 w-28 shrink-0 overflow-hidden rounded-2xl border-2 transition ${
                i === index ? 'border-accent' : 'border-transparent opacity-70'
              }`}
            >
              <img src={photo.url} alt="" className="h-full w-full object-cover" loading="lazy" />
            </button>
          ))}
        </div>
      )}
    </div>
  )
}
