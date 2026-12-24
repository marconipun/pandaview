import { Check, Film, ListChecks, Play, X } from 'lucide-react'
import { useMemo, useState } from 'react'
import { toast } from 'sonner'

import { Button } from '@/components/ui/button'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { errorMessage } from '@/lib/errors'
import { formatDuration } from '@/lib/format'
import { useAssignRooms } from '@/lib/queries'
import { needsCheck, WHOLE_PROPERTY, type Media, type Room } from '@/lib/types'
import { cn } from '@/lib/utils'

import { EvidenceViewer } from './EvidenceViewer'

const ALL = 'all'
const UNSORTED = 'unsorted'
const GENERAL = 'general'
const CHECK = 'check'

/** Which filter a file belongs to: a room id, the whole property (not one room), or not sorted yet. */
const groupOf = (m: Media) =>
  m.room_id !== null
    ? String(m.room_id)
    : m.room_source !== null
      ? GENERAL
      : m.kind === 'video' && m.analysed
        ? 'video' // an analysed video is sorted through its frames; it only shows under All
        : UNSORTED

/** Pictures whose room needs checking come first, least certain at the top. */
const checkFirst = (a: Media, b: Media) =>
  Number(needsCheck(b)) - Number(needsCheck(a)) ||
  (needsCheck(a) ? (a.room_confidence ?? 0) - (b.room_confidence ?? 0) : 0)

interface EvidenceGridProps {
  inspectionId: number
  media: Media[]
  rooms: Room[]
  editable: boolean
  /** An analysis is running, so rooms can't be changed right now. */
  running?: boolean
}

/** Photos and videos, filterable by room. The manager can select several to move or confirm their rooms. */
export function EvidenceGrid({ inspectionId, media, rooms, editable, running = false }: EvidenceGridProps) {
  const [filter, setFilter] = useState<string>(ALL)
  const [open, setOpen] = useState<number | null>(null)
  // The order at the moment the viewer opened, so changing a room there doesn't jump to another picture.
  const [viewing, setViewing] = useState<number[]>([])
  const [selecting, setSelecting] = useState(false)
  const [picked, setPicked] = useState<Set<number>>(new Set())
  const assign = useAssignRooms(inspectionId)
  const roomName = (m: Media) =>
    rooms.find((r) => r.id === m.room_id)?.name ?? (groupOf(m) === GENERAL ? WHOLE_PROPERTY : undefined)

  const chips = useMemo(() => {
    const count = (group: string) => media.filter((m) => groupOf(m) === group).length
    const list = [{ value: ALL, label: 'All', n: media.length }]
    const unsure = media.filter(needsCheck).length
    if (editable && unsure) list.push({ value: CHECK, label: 'Check first', n: unsure })
    rooms.forEach((r) => {
      const n = count(String(r.id))
      if (n) list.push({ value: String(r.id), label: r.name, n })
    })
    if (count(GENERAL)) list.push({ value: GENERAL, label: WHOLE_PROPERTY, n: count(GENERAL) })
    const unsorted = count(UNSORTED)
    if (unsorted && unsorted < media.length) list.push({ value: UNSORTED, label: 'Not sorted yet', n: unsorted })
    return list
  }, [media, rooms, editable])

  const active = chips.some((c) => c.value === filter) ? filter : ALL
  const matching = media.filter((m) => active === ALL || (active === CHECK ? needsCheck(m) : groupOf(m) === active))
  const shown = editable ? [...matching].sort(checkFirst) : matching

  const canSelect = editable && !running && media.some((m) => m.kind !== 'video')
  const selectMode = canSelect && selecting
  const selectable = shown.filter((m) => m.kind !== 'video')
  const selected = selectable.filter((m) => picked.has(m.id))
  const allSelected = selectable.length > 0 && selected.length === selectable.length

  function toggle(id: number) {
    setPicked((prev) => {
      const next = new Set(prev)
      if (!next.delete(id)) next.add(id)
      return next
    })
  }

  function stopSelecting() {
    setSelecting(false)
    setPicked(new Set())
  }

  async function apply(change: { confirm: true } | { room_id: number | null }) {
    const n = `${selected.length} picture${selected.length === 1 ? '' : 's'}`
    try {
      await assign.mutateAsync({ media_ids: selected.map((m) => m.id), ...change })
      setPicked(new Set())
      toast.success(
        'confirm' in change
          ? `${n} confirmed`
          : `${n} moved to ${rooms.find((r) => r.id === change.room_id)?.name ?? WHOLE_PROPERTY}`,
      )
    } catch (err) {
      toast.error(errorMessage(err))
    }
  }

  return (
    <div>
      {canSelect && (
        <div className="mb-3 flex items-center justify-between gap-3">
          <p className="text-sm text-muted-foreground">
            {selectMode
              ? 'Tap pictures to select them.'
              : media.some(needsCheck)
                ? 'The AI isn’t sure about the pictures in amber. Check those first.'
                : 'Wrong room? Select pictures to move them.'}
          </p>
          <div className="flex shrink-0 gap-2">
            {selectMode && (
              <Button
                size="sm"
                variant="ghost"
                onClick={() => setPicked(allSelected ? new Set() : new Set(selectable.map((m) => m.id)))}
              >
                {allSelected ? 'Clear' : 'Select all'}
              </Button>
            )}
            <Button size="sm" variant="outline" onClick={() => (selectMode ? stopSelecting() : setSelecting(true))}>
              {selectMode ? <X /> : <ListChecks />}
              {selectMode ? 'Done' : 'Select'}
            </Button>
          </div>
        </div>
      )}
      {chips.length > 2 && (
        <div className="mb-3 flex gap-2 overflow-x-auto pb-1" role="group" aria-label="Filter by room">
          {chips.map((c) => (
            <button
              key={c.value}
              type="button"
              aria-pressed={active === c.value}
              onClick={() => setFilter(c.value)}
              className={cn(
                'shrink-0 rounded-full border px-3 py-2.5 text-xs font-medium sm:py-1 transition-colors',
                active === c.value ? 'border-ink bg-ink text-ink-foreground' : 'bg-card hover:bg-muted',
                c.value === CHECK && active !== CHECK && 'border-warning bg-warning/15',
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
            disabled={selectMode && m.kind === 'video'}
            aria-pressed={selectMode ? picked.has(m.id) : undefined}
            onClick={() => {
              if (selectMode) return toggle(m.id)
              setViewing(shown.map((s) => s.id))
              setOpen(i)
            }}
            aria-label={`${selectMode ? 'Select' : 'Open'} ${m.kind} ${i + 1}${roomName(m) ? `, ${roomName(m)}` : ''}`}
            className={cn(
              'group relative aspect-[4/3] overflow-hidden rounded-xl bg-muted focus-visible:ring-3 focus-visible:ring-ring/50 focus-visible:outline-none disabled:opacity-40',
              selectMode && picked.has(m.id) && 'ring-3 ring-brand',
            )}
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
            {m.kind === 'frame' && m.timestamp_s != null && (
              <span className="absolute top-2 left-2 inline-flex items-center gap-1 rounded-md bg-black/65 px-1.5 py-0.5 text-[11px] font-medium text-white tabular-nums">
                <Film className="size-3" />
                {formatDuration(m.timestamp_s)}
              </span>
            )}
            {roomName(m) && <RoomTag media={m} name={roomName(m)!} />}
            {selectMode && m.kind !== 'video' && (
              <span
                className={cn(
                  'absolute top-2 right-2 flex size-6 items-center justify-center rounded-full border-2 border-white',
                  picked.has(m.id) ? 'bg-brand text-brand-foreground' : 'bg-black/35',
                )}
              >
                {picked.has(m.id) && <Check className="size-4" />}
              </span>
            )}
          </button>
        ))}
      </div>
      {selectMode && selected.length > 0 && (
        <div
          role="toolbar"
          aria-label="Selected pictures"
          className="sticky bottom-4 z-10 mt-4 flex items-center gap-2 rounded-xl bg-ink p-3 text-ink-foreground shadow-lg"
        >
          <span className="mr-auto px-1 text-sm whitespace-nowrap">{selected.length} selected</span>
          <Select
            value=""
            disabled={assign.isPending}
            onValueChange={(v) => apply({ room_id: v === GENERAL ? null : Number(v) })}
          >
            <SelectTrigger
              aria-label="Move selected to a room"
              className="w-28 border-white/20 bg-white/10 text-white data-placeholder:text-white sm:w-40"
            >
              <SelectValue placeholder="Move to…" />
            </SelectTrigger>
            <SelectContent position="popper" side="top">
              {rooms.map((r) => (
                <SelectItem key={r.id} value={String(r.id)}>
                  {r.name}
                </SelectItem>
              ))}
              <SelectItem value={GENERAL}>{WHOLE_PROPERTY}</SelectItem>
            </SelectContent>
          </Select>
          <Button
            disabled={assign.isPending || selected.some((m) => m.room_source === null)}
            title="Keep the rooms they are in"
            onClick={() => apply({ confirm: true })}
          >
            <Check />
            Confirm
          </Button>
        </div>
      )}
      <EvidenceViewer media={viewing.flatMap((id) => media.find((m) => m.id === id) ?? [])} rooms={rooms} index={open} onIndexChange={setOpen} editable={editable} />
    </div>
  )
}

/** Room label on a tile; the AI's guesses show their confidence, shaky ones in amber. */
function RoomTag({ media, name }: { media: Media; name: string }) {
  const ai = media.room_source === 'ai' && media.room_confidence != null
  const low = needsCheck(media)
  return (
    <span
      className={cn(
        'absolute bottom-2 left-2 max-w-[calc(100%-1rem)] truncate rounded-md px-1.5 py-0.5 text-[11px] font-medium',
        low ? 'bg-warning text-ink' : 'bg-white/90 text-ink',
      )}
      title={ai ? `AI suggestion, ${Math.round(media.room_confidence! * 100)}% confident` : 'Set by the manager'}
    >
      {name}
      {ai && ` · ${Math.round(media.room_confidence! * 100)}%`}
    </span>
  )
}
