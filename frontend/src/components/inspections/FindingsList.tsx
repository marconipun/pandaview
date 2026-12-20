import { Bot, Film } from 'lucide-react'
import { useState } from 'react'

import { RoomKindIcon } from '@/components/properties/RoomKindIcon'
import { formatDuration } from '@/lib/format'
import { WHOLE_PROPERTY, type Finding, type Media, type Room } from '@/lib/types'

import { EvidenceViewer } from './EvidenceViewer'
import { SeverityBadge } from './SeverityBadge'

interface FindingsListProps {
  findings: Finding[]
  media: Media[]
  rooms: Room[]
}

/** Draft findings grouped by room, each with its evidence photo or video moment. Read-only until M6. */
export function FindingsList({ findings, media, rooms }: FindingsListProps) {
  const [open, setOpen] = useState<Media | null>(null)
  const groups = [
    ...rooms.map((r) => ({ key: String(r.id), room: r as Room | null, items: findings.filter((f) => f.room_id === r.id) })),
    { key: 'general', room: null, items: findings.filter((f) => f.room_id === null) },
  ].filter((g) => g.items.length)

  return (
    <div className="space-y-5">
      {groups.map((g) => (
        <div key={g.key}>
          <h3 className="mb-2 flex items-center gap-2 text-sm font-semibold">
            {g.room && <RoomKindIcon kind={g.room.kind} className="size-4 text-brand" />}
            {g.room?.name ?? WHOLE_PROPERTY}
            <span className="font-normal text-muted-foreground">· {g.items.length}</span>
          </h3>
          <ul className="space-y-2">
            {g.items.map((f) => {
              const evidence = media.find((m) => m.id === f.evidence_media_id)
              return (
                <li key={f.id} className="flex gap-3 rounded-xl border bg-card p-3">
                  {evidence ? (
                    <button
                      type="button"
                      onClick={() => setOpen(evidence)}
                      aria-label={`Open evidence for ${f.item}`}
                      className="relative size-16 shrink-0 overflow-hidden rounded-lg bg-muted sm:size-20"
                    >
                      <img src={evidence.thumb_url} alt="" className="size-full object-cover" loading="lazy" />
                      {f.evidence_timestamp_s != null && (
                        <span className="absolute right-1 bottom-1 inline-flex items-center gap-0.5 rounded bg-black/65 px-1 text-[10px] font-medium text-white tabular-nums">
                          <Film className="size-2.5" />
                          {formatDuration(f.evidence_timestamp_s)}
                        </span>
                      )}
                    </button>
                  ) : (
                    <span className="size-16 shrink-0 rounded-lg bg-muted sm:size-20" />
                  )}
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <p className="font-medium">{f.item}</p>
                      <SeverityBadge severity={f.severity} />
                    </div>
                    <p className="mt-0.5 text-sm text-muted-foreground">{f.condition}</p>
                    <p className="mt-1 text-sm">
                      <span className="text-muted-foreground">Action: </span>
                      {f.recommended_action}
                    </p>
                    {f.source === 'ai' && (
                      <p className="mt-1 inline-flex items-center gap-1 text-[11px] text-muted-foreground">
                        <Bot className="size-3" />
                        AI draft{f.confidence != null && ` · ${Math.round(f.confidence * 100)}% sure`} · needs your review
                      </p>
                    )}
                  </div>
                </li>
              )
            })}
          </ul>
        </div>
      ))}
      <EvidenceViewer
        media={open ? [open] : []}
        rooms={rooms}
        index={open ? 0 : null}
        onIndexChange={(i) => i === null && setOpen(null)}
        editable={false}
      />
    </div>
  )
}
