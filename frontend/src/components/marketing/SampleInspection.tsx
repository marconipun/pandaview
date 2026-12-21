import { Bot, UserCheck } from 'lucide-react'
import { useState } from 'react'

import { SeverityBadge } from '@/components/inspections/SeverityBadge'
import type { Severity } from '@/lib/types'
import { cn } from '@/lib/utils'

interface Sample {
  room: string
  photo: string
  time: string
  confidence: number
  item: string
  condition: string
  action: string
  severity: Severity
  /** Where the issue is in the photo, in percent. */
  spot: { x: number; y: number }
}

/** Made-up results on stock photos; the page labels them as a sample. */
const SAMPLES: Sample[] = [
  {
    room: 'Kitchen',
    photo: '/marketing/kitchen.webp',
    time: '0:42',
    confidence: 94,
    item: 'Kitchen tap',
    condition: 'Drips when fully closed',
    action: 'Replace the tap washer',
    severity: 'medium',
    spot: { x: 61, y: 50 },
  },
  {
    room: 'Living room',
    photo: '/marketing/living-room.webp',
    time: '1:15',
    confidence: 97,
    item: 'Wooden floor',
    condition: 'Varnish worn along the walkway',
    action: 'Sand and reseal the worn strip',
    severity: 'low',
    spot: { x: 57, y: 87 },
  },
  {
    room: 'Bedroom',
    photo: '/marketing/bedroom.webp',
    time: '2:08',
    confidence: 58,
    item: 'Window blind',
    condition: 'Two bent slats, won’t close fully',
    action: 'Replace the blind',
    severity: 'low',
    spot: { x: 26, y: 24 },
  },
]

/** A small working preview of an inspection: pick a room, see its picture and finding, approve it. */
export function SampleInspection() {
  const [index, setIndex] = useState(0)
  const [approved, setApproved] = useState<Set<number>>(new Set())
  const s = SAMPLES[index]
  const done = approved.has(index)

  return (
    <figure className="overflow-hidden rounded-2xl bg-card text-foreground shadow-2xl shadow-black/40">
      <div className="flex border-b" role="group" aria-label="Choose a room">
        {SAMPLES.map((r, i) => (
          <button
            key={r.room}
            type="button"
            aria-pressed={i === index}
            onClick={() => setIndex(i)}
            className={cn(
              '-mb-px flex-1 border-b-2 px-2 py-3 text-sm font-medium transition-colors outline-none focus-visible:bg-muted',
              i === index ? 'border-brand' : 'border-transparent text-muted-foreground hover:text-foreground',
            )}
          >
            {r.room}
          </button>
        ))}
      </div>

      <div className="relative aspect-[4/3] bg-muted">
        {SAMPLES.map((r, i) => (
          <img
            key={r.photo}
            src={r.photo}
            alt={i === index ? `Sample photo of a ${r.room.toLowerCase()}` : ''}
            width={1120}
            height={840}
            className={cn(
              'absolute inset-0 size-full object-cover transition-opacity duration-300 motion-reduce:transition-none',
              i === index ? 'opacity-100' : 'opacity-0',
            )}
          />
        ))}
        <span
          aria-hidden="true"
          className="absolute size-12 -translate-x-1/2 -translate-y-1/2 rounded-full border-3 border-brand bg-brand/20 ring-2 ring-white transition-[left,top] duration-300 motion-reduce:transition-none"
          style={{ left: `${s.spot.x}%`, top: `${s.spot.y}%` }}
        />
        <span
          className={cn(
            'absolute bottom-3 left-3 rounded-md px-2 py-1 text-xs font-medium text-ink',
            s.confidence < 60 ? 'bg-warning' : 'bg-white/90',
          )}
        >
          {s.room} · {s.confidence}% sure
        </span>
        <span className="absolute right-3 bottom-3 rounded-md bg-black/65 px-2 py-1 text-xs font-medium text-white tabular-nums">
          {s.time}
        </span>
      </div>

      <div className="flex items-end justify-between gap-4 p-4 sm:p-5" aria-live="polite">
        <div className="min-w-0">
          <p className="flex items-center gap-2 font-semibold">
            {s.item}
            <SeverityBadge severity={s.severity} />
          </p>
          <p className="mt-1 text-sm text-muted-foreground">{s.condition}</p>
          <p className="mt-1 text-sm">{s.action}</p>
          <p className={cn('mt-2 flex items-center gap-1.5 text-xs', done ? 'text-brand-strong' : 'text-muted-foreground')}>
            {done ? <UserCheck className="size-3.5" /> : <Bot className="size-3.5" />}
            {done ? 'Checked by you' : 'AI draft, needs your review'}
          </p>
        </div>
        <button
          type="button"
          onClick={() =>
            setApproved((prev) => {
              const next = new Set(prev)
              if (!next.delete(index)) next.add(index)
              return next
            })
          }
          className={cn(
            'shrink-0 rounded-lg border px-3 py-2 text-sm font-medium transition-colors outline-none focus-visible:ring-3 focus-visible:ring-ring/50',
            done ? 'hover:bg-muted' : 'border-ink bg-ink text-ink-foreground hover:bg-ink/85',
          )}
        >
          {done ? 'Undo' : 'Approve'}
        </button>
      </div>
      <figcaption className="border-t px-4 py-2.5 text-xs text-muted-foreground sm:px-5">
        Sample inspection with made-up results.
      </figcaption>
    </figure>
  )
}
