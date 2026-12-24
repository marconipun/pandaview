import { Bot, Film, Pencil, Trash2, UserCheck } from 'lucide-react'
import { useState } from 'react'
import { toast } from 'sonner'

import { ConfirmDialog } from '@/components/common/ConfirmDialog'
import { FindingQuoteAction } from '@/components/quotes/FindingQuoteAction'
import { RoomKindIcon } from '@/components/properties/RoomKindIcon'
import { Button } from '@/components/ui/button'
import { errorMessage } from '@/lib/errors'
import { formatDuration } from '@/lib/format'
import { useDeleteFinding } from '@/lib/queries'
import { WHOLE_PROPERTY, type Finding, type Media, type Room } from '@/lib/types'
import { cn } from '@/lib/utils'

import { EvidenceViewer } from './EvidenceViewer'
import { FindingDialog } from './FindingDialog'
import { SeverityBadge } from './SeverityBadge'

interface FindingsListProps {
  inspectionId: number
  findings: Finding[]
  media: Media[]
  rooms: Room[]
  /** The manager can edit and delete until the inspection is completed. */
  editable: boolean
  /** On a completed inspection: show each finding's repair status and quotes (M8). */
  quotes?: { isManager: boolean }
}

/** Findings grouped by room, each with its evidence photo or video moment. */
export function FindingsList({ inspectionId, findings, media, rooms, editable, quotes }: FindingsListProps) {
  const [open, setOpen] = useState<Media | null>(null)
  const remove = useDeleteFinding()

  async function deleteFinding(id: number) {
    try {
      await remove.mutateAsync(id)
      toast.success('Finding deleted')
    } catch (err) {
      toast.error(errorMessage(err))
    }
  }

  const groups = [
    ...rooms.map((r) => ({ key: String(r.id), room: r as Room | null, items: findings.filter((f) => f.room_id === r.id) })),
    { key: 'general', room: null, items: findings.filter((f) => f.room_id === null) },
  ].filter((g) => g.items.length)

  return (
    <div className="space-y-5">
      {groups.map((g) => (
        <div key={g.key}>
          <h3 className="mb-2 flex items-center gap-2 text-sm font-semibold">
            {g.room && <RoomKindIcon kind={g.room.kind} className="size-4 text-brand-strong" />}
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
                    <Origin finding={f} editable={editable} />
                    {quotes && <FindingQuoteAction finding={f} isManager={quotes.isManager} />}
                  </div>
                  {editable && (
                    <div className="flex shrink-0 flex-col gap-1 sm:flex-row">
                      <FindingDialog
                        inspectionId={inspectionId}
                        rooms={rooms}
                        media={media}
                        finding={f}
                        trigger={
                          <Button size="icon-sm" variant="ghost" aria-label={`Edit ${f.item}`}>
                            <Pencil />
                          </Button>
                        }
                      />
                      <ConfirmDialog
                        title="Delete this finding?"
                        description={`“${f.item}” will be removed from this inspection. This can’t be undone.`}
                        confirmLabel="Delete finding"
                        onConfirm={() => deleteFinding(f.id)}
                        trigger={
                          <Button
                            size="icon-sm"
                            variant="ghost"
                            aria-label={`Delete ${f.item}`}
                            className="text-muted-foreground hover:bg-destructive/10 hover:text-destructive"
                          >
                            <Trash2 />
                          </Button>
                        }
                      />
                    </div>
                  )}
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

/** Where a finding came from, so reviewed ones stand out from untouched AI drafts. */
function Origin({ finding: f, editable }: { finding: Finding; editable: boolean }) {
  const byPerson = f.source === 'manual' || f.edited
  const Icon = byPerson ? UserCheck : Bot
  const who = editable ? 'you' : 'the manager'
  const sure = f.confidence != null ? ` · ${Math.round(f.confidence * 100)}% sure` : ''
  const label =
    f.source === 'manual'
      ? `Added by ${who}`
      : f.edited
        ? `Found by AI, edited by ${who}`
        : editable
          ? `AI draft${sure} · needs your review`
          : `Found by AI${sure}`
  return (
    <p className={cn('mt-1 inline-flex items-center gap-1 text-[11px]', byPerson ? 'text-brand-strong' : 'text-muted-foreground')}>
      <Icon className="size-3 shrink-0" />
      {label}
    </p>
  )
}
