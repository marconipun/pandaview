import { ChevronLeft, ChevronRight, Trash2 } from 'lucide-react'
import { useEffect, useRef } from 'react'
import { toast } from 'sonner'

import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogDescription, DialogTitle } from '@/components/ui/dialog'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { errorMessage } from '@/lib/errors'
import { formatBytes, formatDuration } from '@/lib/format'
import { useDeleteMedia, useSetMediaRoom } from '@/lib/queries'
import { LOW_CONFIDENCE, WHOLE_PROPERTY, type Media, type Room } from '@/lib/types'

const WHOLE = 'whole'
const REUSE_LINK_MS = 30 * 60 * 1000

/**
 * Signed links change every time the inspection is reloaded (e.g. after tagging a room).
 * Keep using the first link for a while so a playing video isn't restarted.
 */
function useStableLinks() {
  const links = useRef(new Map<number, { url: string; at: number }>())
  return (item: Media) => {
    const known = links.current.get(item.id)
    if (known && Date.now() - known.at < REUSE_LINK_MS) return known.url
    links.current.set(item.id, { url: item.url, at: Date.now() })
    return item.url
  }
}

interface EvidenceViewerProps {
  media: Media[]
  rooms: Room[]
  index: number | null
  onIndexChange: (index: number | null) => void
  editable: boolean
}

/** Full-size photo or video player, with room tagging and delete for the manager. */
export function EvidenceViewer({ media, rooms, index, onIndexChange, editable }: EvidenceViewerProps) {
  const open = index !== null && index < media.length
  const item = open ? media[index] : null
  const count = media.length
  const setRoom = useSetMediaRoom()
  const remove = useDeleteMedia()
  const stableUrl = useStableLinks()

  useEffect(() => {
    if (!open) return
    const onKey = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement | null)?.closest('video, [role="combobox"], [role="listbox"]')) return
      if (e.key === 'ArrowRight') onIndexChange((index + 1) % count)
      if (e.key === 'ArrowLeft') onIndexChange((index - 1 + count) % count)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [open, index, count, onIndexChange])

  async function changeRoom(value: string) {
    if (!item) return
    try {
      await setRoom.mutateAsync({ mediaId: item.id, roomId: value === WHOLE ? null : Number(value) })
      toast.success(`Moved to ${rooms.find((r) => r.id === Number(value))?.name ?? WHOLE_PROPERTY}`)
    } catch (err) {
      toast.error(errorMessage(err))
    }
  }

  async function deleteItem() {
    if (!item) return
    try {
      await remove.mutateAsync(item.id)
      toast.success(item.kind === 'video' ? 'Video deleted' : 'Photo deleted')
      onIndexChange(count > 1 ? Math.min(index!, count - 2) : null)
    } catch (err) {
      toast.error(errorMessage(err))
    }
  }

  const room = rooms.find((r) => r.id === item?.room_id)
  // An analysed video is sorted through its frames, so it has no room of its own.
  const byFrames = item?.kind === 'video' && item.analysed && item.room_source === null
  const roomLabel = room?.name ?? (item?.room_source ? WHOLE_PROPERTY : byFrames ? 'Sorted by its frames' : 'Not sorted yet')
  const aiConfidence = item?.room_source === 'ai' && item.room_confidence != null ? item.room_confidence : null
  return (
    <Dialog open={open} onOpenChange={(o) => !o && onIndexChange(null)}>
      <DialogContent className="max-w-[calc(100%-1rem)] gap-0 overflow-hidden bg-ink p-0 text-white ring-white/10 sm:max-w-5xl">
        <DialogTitle className="sr-only">{item?.kind === 'video' ? 'Walkthrough video' : 'Inspection photo'}</DialogTitle>
        <DialogDescription className="sr-only">
          {open ? index + 1 : 0} of {count}
        </DialogDescription>
        {item && (
          <>
            <div className="relative flex items-center justify-center bg-black">
              {item.kind === 'video' ? (
                <video
                  key={item.id}
                  src={stableUrl(item)}
                  poster={item.thumb_url}
                  controls
                  playsInline
                  preload="metadata"
                  className="max-h-[75svh] w-full bg-black"
                />
              ) : (
                <img
                  src={stableUrl(item)}
                  alt={`Inspection photo ${index! + 1}${room ? `, ${room.name}` : ''}`}
                  className="max-h-[75svh] w-full object-contain"
                  width={item.width ?? undefined}
                  height={item.height ?? undefined}
                />
              )}
              {count > 1 && (
                <>
                  <Button
                    size="icon"
                    variant="secondary"
                    aria-label="Previous"
                    className="absolute top-1/2 left-3 -translate-y-1/2 rounded-full bg-black/50 text-white hover:bg-black/70"
                    onClick={() => onIndexChange((index! - 1 + count) % count)}
                  >
                    <ChevronLeft />
                  </Button>
                  <Button
                    size="icon"
                    variant="secondary"
                    aria-label="Next"
                    className="absolute top-1/2 right-3 -translate-y-1/2 rounded-full bg-black/50 text-white hover:bg-black/70"
                    onClick={() => onIndexChange((index! + 1) % count)}
                  >
                    <ChevronRight />
                  </Button>
                </>
              )}
            </div>
            <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-3">
              <span className="min-w-0 text-sm text-white/70">
                {index! + 1} / {count} · {item.kind === 'video' ? 'Video' : item.kind === 'frame' ? 'Video frame' : 'Photo'}
                {item.duration_s != null && ` · ${formatDuration(item.duration_s)}`}
                {item.kind === 'video' && ` · ${formatBytes(item.size_bytes)}`}
                {item.kind === 'frame' && item.timestamp_s != null && ` at ${formatDuration(item.timestamp_s)}`}
                {(!editable || byFrames) && ` · ${roomLabel}`}
                {aiConfidence != null && (
                  <span className={aiConfidence < LOW_CONFIDENCE ? 'text-warning' : undefined}>
                    {' '}
                    · AI {Math.round(aiConfidence * 100)}% sure
                  </span>
                )}
                {item.room_source === 'human' && ` · checked by ${editable ? 'you' : 'the manager'}`}
              </span>
              {editable && (
                <div className="flex items-center gap-2">
                  {!byFrames && (
                    <Select
                      value={item.room_id ? String(item.room_id) : item.room_source ? WHOLE : ''}
                      onValueChange={changeRoom}
                    >
                      <SelectTrigger
                        className="h-8 w-44 border-white/15 bg-white/10 text-white data-placeholder:text-white/70"
                        aria-label="Room shown in this file"
                        disabled={setRoom.isPending}
                      >
                        <SelectValue placeholder="Not sorted yet" />
                      </SelectTrigger>
                      <SelectContent>
                        {rooms.map((r) => (
                          <SelectItem key={r.id} value={String(r.id)}>
                            {r.name}
                          </SelectItem>
                        ))}
                        <SelectItem value={WHOLE}>{WHOLE_PROPERTY}</SelectItem>
                      </SelectContent>
                    </Select>
                  )}
                  <Button size="sm" variant="destructive" disabled={remove.isPending} onClick={deleteItem}>
                    <Trash2 />
                    Delete
                  </Button>
                </div>
              )}
            </div>
          </>
        )}
      </DialogContent>
    </Dialog>
  )
}
