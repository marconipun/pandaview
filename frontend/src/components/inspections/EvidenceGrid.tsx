import { Play } from 'lucide-react'
import { useMemo, useState } from 'react'

import { formatDuration } from '@/lib/format'
import type { Media, Room } from '@/lib/types'
import { cn } from '@/lib/utils'

import { EvidenceViewer } from './EvidenceViewer'

const ALL = 'all'
const UNSORTED = 'unsorted'

interface EvidenceGridProps {
  media: Media[]
  rooms: Room[]
  editable: boolean
}

/** Thumbnails of an inspection's photos and videos, filterable by room. */
export function EvidenceGrid({ media, rooms, editable }: EvidenceGridProps) {
  const [filter, setFilter] = useState<string>(ALL)
  const [open, setOpen] = useState<number | null>(null)
  const roomName = (id: number | null) => rooms.find((r) => r.id === id)?.name

  const chips = useMemo(() => {
    const count = (pred: (m: Media) => boolean) => media.filter(pred).length
    const list = [{ value: ALL, label: 'All', n: media.length }]
    rooms.forEach((r) => {
      const n = count((m) => m.room_id === r.id)
      if (n) list.push({ value: String(r.id), label: r.name, n })
    })
    const unsorted = count((m) => m.room_id === null)
    if (unsorted && unsorted < media.length) list.push({ value: UNSORTED, label: 'Not sorted yet', n: unsorted })
    return list
  }, [media, rooms])

  const active = chips.some((c) => c.value === filter) ? filter : ALL
  const shown = media.filter((m) =>
    active === ALL ? true : active === UNSORTED ? m.room_id === null : m.room_id === Number(active),
  )

  return (
    <div>
      {chips.length > 2 && (
        <div className="mb-3 flex gap-2 overflow-x-auto pb-1" role="group" aria-label="Filter by room">
          {chips.map((c) => (
            <button
              key={c.value}
              type="button"
              aria-pressed={active === c.value}
              onClick={() => setFilter(c.value)}
              className={cn(
                'shrink-0 rounded-full border px-3 py-1 text-xs font-medium transition-colors',
                active === c.value ? 'border-ink bg-ink text-ink-foreground' : 'bg-card hover:bg-muted',
              )}
            >
              {c.label} <span className="opacity-60">{c.n}</span>
            </button>
          ))}
        </div>
      )}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
        {shown.map((m, i) => (
          <button
            key={m.id}
            type="button"
            onClick={() => setOpen(i)}
            aria-label={`Open ${m.kind} ${i + 1}${roomName(m.room_id) ? `, ${roomName(m.room_id)}` : ''}`}
            className="group relative aspect-[4/3] overflow-hidden rounded-xl bg-muted focus-visible:ring-3 focus-visible:ring-ring/50 focus-visible:outline-none"
          >
            <img
              src={m.thumb_url}
              alt=""
              loading="lazy"
              className="size-full object-cover transition-transform duration-300 group-hover:scale-105"
            />
            {m.kind === 'video' && (
              <>
                <span className="absolute inset-0 flex items-center justify-center bg-black/15">
                  <span className="flex size-11 items-center justify-center rounded-full bg-black/55 text-white backdrop-blur-sm">
                    <Play className="ml-0.5 size-5 fill-current" />
                  </span>
                </span>
                {m.duration_s != null && (
                  <span className="absolute right-2 bottom-2 rounded-md bg-black/65 px-1.5 py-0.5 text-[11px] font-medium text-white tabular-nums">
                    {formatDuration(m.duration_s)}
                  </span>
                )}
              </>
            )}
            {roomName(m.room_id) && (
              <span className="absolute bottom-2 left-2 max-w-[70%] truncate rounded-md bg-white/90 px-1.5 py-0.5 text-[11px] font-medium text-ink">
                {roomName(m.room_id)}
              </span>
            )}
          </button>
        ))}
      </div>
      <EvidenceViewer media={shown} rooms={rooms} index={open} onIndexChange={setOpen} editable={editable} />
    </div>
  )
}
