import { CalendarClock, StickyNote, Video } from 'lucide-react'

import { SeverityBadge } from '@/components/inspections/SeverityBadge'
import { formatDuration, formatDay } from '@/lib/format'
import type { JobFinding } from '@/lib/types'

/** The issue to be quoted for: what, where, how bad, the evidence, and the manager's note. */
export function JobSummary({ finding: f, note, neededBy }: { finding: JobFinding; note: string | null; neededBy: string | null }) {
  const e = f.evidence
  return (
    <section className="flex flex-col gap-4 rounded-2xl border bg-card p-5 sm:flex-row sm:p-6">
      {e && (
        <a
          href={e.url}
          target="_blank"
          rel="noreferrer"
          className="relative block w-full shrink-0 self-start overflow-hidden rounded-xl bg-muted sm:w-56"
        >
          <img src={e.thumb_url} alt={`Evidence for ${f.item}`} className="aspect-[4/3] w-full object-cover" />
          {e.kind !== 'photo' && e.timestamp_s != null && (
            <span className="absolute bottom-2 left-2 inline-flex items-center gap-1 rounded bg-ink/80 px-1.5 py-0.5 text-xs font-medium text-white">
              <Video className="size-3.5" />
              {formatDuration(e.timestamp_s)}
            </span>
          )}
        </a>
      )}
      <div className="min-w-0 flex-1">
        <p className="text-sm text-muted-foreground">{f.room_name}</p>
        <div className="mt-0.5 flex flex-wrap items-center gap-2">
          <h2 className="text-xl font-semibold">{f.item}</h2>
          <SeverityBadge severity={f.severity} />
        </div>
        <p className="mt-2">{f.condition}</p>
        <p className="mt-2 text-sm">
          <span className="font-medium">Recommended action: </span>
          {f.recommended_action}
        </p>
        {(note || neededBy) && (
          <div className="mt-4 space-y-1.5 rounded-xl bg-brand-soft p-3 text-sm">
            {note && (
              <p className="flex gap-2">
                <StickyNote className="mt-0.5 size-4 shrink-0 text-brand-strong" />
                {note}
              </p>
            )}
            {neededBy && (
              <p className="flex gap-2">
                <CalendarClock className="mt-0.5 size-4 shrink-0 text-brand-strong" />
                Needed by {formatDay(neededBy)}
              </p>
            )}
          </div>
        )}
      </div>
    </section>
  )
}
