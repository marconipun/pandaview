import { Camera, CheckCircle2, ClipboardCheck, PenLine, Video } from 'lucide-react'

import { LogoMark } from '@/components/brand/Logo'
import { SeverityBadge } from '@/components/inspections/SeverityBadge'
import { RoomKindIcon } from '@/components/properties/RoomKindIcon'
import { formatDate, formatDuration } from '@/lib/format'
import {
  INSPECTION_TYPE_LABELS,
  ROOM_KIND_LABELS,
  SEVERITY_LABELS,
  type Report,
  type ReportEvidence,
  type ReportFinding,
  type Severity,
} from '@/lib/types'
import { cn } from '@/lib/utils'

const SEVERITIES: Severity[] = ['urgent', 'high', 'medium', 'low']

function dateTime(iso: string) {
  const d = new Date(/[zZ]|[+-]\d\d:?\d\d$/.test(iso) ? iso : `${iso}Z`)
  return d.toLocaleString(undefined, { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' })
}

function EvidenceThumb({ e, className }: { e: ReportEvidence; className?: string }) {
  const at = e.timestamp_s != null && e.kind !== 'photo' ? formatDuration(e.timestamp_s) : null
  return (
    <a href={e.url} target="_blank" rel="noreferrer" className={cn('group relative block overflow-hidden rounded-lg bg-muted', className)}>
      <img src={e.thumb_url} alt="" loading="eager" className="aspect-[4/3] w-full object-cover" />
      {at && (
        <span className="absolute bottom-1 left-1 inline-flex items-center gap-1 rounded bg-ink/80 px-1.5 py-0.5 text-[10px] font-medium text-white">
          <Video className="size-3" />
          {at}
        </span>
      )}
    </a>
  )
}

function FindingRow({ f }: { f: ReportFinding }) {
  return (
    <li className="flex gap-4 py-4 break-inside-avoid">
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2">
          <p className="font-semibold">{f.item}</p>
          <SeverityBadge severity={f.severity} />
        </div>
        <p className="mt-1 text-sm">{f.condition}</p>
        <p className="mt-1.5 text-sm">
          <span className="font-medium">Action: </span>
          {f.recommended_action}
        </p>
        <p className="mt-1.5 text-xs text-muted-foreground">
          {f.source === 'ai' ? `Suggested by AI, ${f.edited ? 'edited and ' : ''}checked by the manager` : 'Added by the manager'}
        </p>
      </div>
      {f.evidence && <EvidenceThumb e={f.evidence} className="w-28 shrink-0 self-start sm:w-36" />}
    </li>
  )
}

/** The report itself: the same layout on screen, in print and in "Save as PDF". */
export function ReportDocument({ report }: { report: Report }) {
  const total = SEVERITIES.reduce((n, s) => n + report.severity_counts[s], 0)
  const meta: [string, string][] = [
    ['Inspection', `${INSPECTION_TYPE_LABELS[report.inspection_type]}`],
    ['Started', formatDate(report.started_at)],
    ['Completed', formatDate(report.completed_at)],
    ['Property manager', report.manager_name ?? '—'],
    ['Landlord', report.landlord_name ?? '—'],
    ['Report created', formatDate(report.created_at)],
  ]

  return (
    <article className="overflow-hidden rounded-2xl border bg-card print:overflow-visible print:rounded-none print:border-0">
      <header className="bg-ink px-5 py-6 text-ink-foreground sm:px-8">
        <div className="flex items-center justify-between gap-4">
          <span className="inline-flex items-center gap-2.5">
            <LogoMark tile={false} className="size-8" />
            <span className="font-heading text-lg font-bold">
              Panda<span className="text-brand">View</span>
            </span>
          </span>
          <span className="text-sm font-medium text-brand">Inspection report</span>
        </div>
        <h1 className="mt-6 text-2xl font-bold break-words sm:text-3xl">{report.property_name}</h1>
        <p className="mt-1 text-ink-foreground/80">{report.address}</p>
      </header>
      <div className="h-1 bg-brand" />

      <div className="px-5 py-6 sm:px-8">
        <dl className="grid grid-cols-2 gap-x-6 gap-y-3 text-sm sm:grid-cols-3">
          {meta.map(([k, v]) => (
            <div key={k}>
              <dt className="text-muted-foreground">{k}</dt>
              <dd className="font-medium">{v}</dd>
            </div>
          ))}
        </dl>

        <section className="mt-6 rounded-xl bg-brand-soft p-4 break-inside-avoid">
          <h2 className="flex items-center gap-2 font-semibold">
            <ClipboardCheck className="size-5 text-brand-strong" />
            Summary
          </h2>
          <p className="mt-1 text-sm">
            {total === 0
              ? 'No issues were recorded in this inspection.'
              : `${total} issue${total === 1 ? '' : 's'} recorded across ${report.rooms.filter((r) => r.findings.length).length} area${report.rooms.filter((r) => r.findings.length).length === 1 ? '' : 's'}.`}
          </p>
          {total > 0 && (
            <div className="mt-3 flex flex-wrap gap-2">
              {SEVERITIES.filter((s) => report.severity_counts[s]).map((s) => (
                <span key={s} className="inline-flex items-center gap-1.5 rounded-full bg-card px-2.5 py-1 text-sm">
                  <SeverityBadge severity={s} />
                  {report.severity_counts[s]} {SEVERITY_LABELS[s].toLowerCase()}
                </span>
              ))}
            </div>
          )}
        </section>

        {report.rooms.map((room) => (
          <section key={room.id ?? 'whole'} className="mt-8 break-inside-avoid-page">
            <h2 className="flex items-center gap-3 border-b pb-2 text-lg font-semibold break-after-avoid">
              <span className="flex size-8 shrink-0 items-center justify-center rounded-lg bg-brand-soft text-brand-strong">
                {room.kind ? <RoomKindIcon kind={room.kind} className="size-4" /> : <Camera className="size-4" />}
              </span>
              <span className="min-w-0 flex-1">{room.name}</span>
              <span className="text-sm font-normal text-muted-foreground">
                {room.kind && ROOM_KIND_LABELS[room.kind] !== room.name ? ROOM_KIND_LABELS[room.kind] : ''}
              </span>
            </h2>
            {room.findings.length ? (
              <ul className="divide-y">
                {room.findings.map((f, i) => (
                  <FindingRow key={i} f={f} />
                ))}
              </ul>
            ) : (
              <p className="flex items-center gap-2 py-3 text-sm text-muted-foreground">
                <CheckCircle2 className="size-4 text-brand-strong" />
                No issues recorded
              </p>
            )}
            {room.photos.length > 0 && (
              <div className="mt-2 grid grid-cols-3 gap-2 sm:grid-cols-6 print:grid-cols-6">
                {room.photos.map((p, i) => (
                  <EvidenceThumb key={i} e={p} />
                ))}
              </div>
            )}
          </section>
        ))}

        <section className="mt-10 break-inside-avoid">
          <h2 className="flex items-center gap-2 border-b pb-2 text-lg font-semibold">
            <PenLine className="size-5 text-brand-strong" />
            Acknowledgements
          </h2>
          {report.signatures.length ? (
            <ul className="mt-3 grid gap-3 sm:grid-cols-2">
              {report.signatures.map((s, i) => (
                <li key={i} className="rounded-xl border p-3 break-inside-avoid">
                  {s.image_url && <img src={s.image_url} alt={`Signature of ${s.name}`} className="h-16 w-auto max-w-full" />}
                  <p className="font-medium">{s.name}</p>
                  <p className="text-xs text-muted-foreground">
                    Read and acknowledged on {dateTime(s.signed_at)}
                    {s.via === 'app' ? ' · signed in PandaView' : ' · through a shared link'}
                  </p>
                </li>
              ))}
            </ul>
          ) : (
            <p className="py-3 text-sm text-muted-foreground">Not acknowledged yet.</p>
          )}
        </section>

        <p className="mt-10 border-t pt-4 text-xs text-muted-foreground">
          AI suggestions in this report were reviewed by a person before it was created. Report #{report.id}, made with
          PandaView.
        </p>
      </div>
    </article>
  )
}
