import { CheckCircle2, CircleAlert, FileVideo, Image as ImageIcon, Loader2, RotateCw, Upload, X } from 'lucide-react'
import { useEffect, useId, useRef, useState, type DragEvent } from 'react'

import { Button } from '@/components/ui/button'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { errorMessage } from '@/lib/errors'
import { formatBytes } from '@/lib/format'
import { useInvalidateInspection } from '@/lib/queries'
import type { MediaKind, Room, UploadLimits } from '@/lib/types'
import { uploadEvidence, videoDuration } from '@/lib/upload'
import { cn } from '@/lib/utils'

const ACCEPT = 'image/jpeg,image/png,image/webp,image/heic,image/heif,.heic,.heif,video/mp4,video/quicktime,video/webm,.mov,.mp4,.webm,.m4v'
const PHOTO_EXT = /\.(jpe?g|png|webp|heic|heif)$/i
const VIDEO_EXT = /\.(mp4|mov|webm|m4v)$/i
const AUTO = 'auto'
const PARALLEL = 2

type ItemStatus = 'queued' | 'uploading' | 'checking' | 'done' | 'failed'

interface Item {
  key: number
  file: File
  kind: MediaKind
  roomId: number | null
  progress: number
  status: ItemStatus
  error?: string
  controller?: AbortController
}

function kindOf(file: File): MediaKind | null {
  if (file.type.startsWith('video/') || VIDEO_EXT.test(file.name)) return 'video'
  if (file.type.startsWith('image/') || PHOTO_EXT.test(file.name)) return 'photo'
  return null
}

interface EvidenceUploaderProps {
  inspectionId: number
  rooms: Room[]
  limits: UploadLimits
}

/** Pick or drop photos and videos; each uploads in chunks with its own progress bar and retry. */
export function EvidenceUploader({ inspectionId, rooms, limits }: EvidenceUploaderProps) {
  const inputId = useId()
  const inputRef = useRef<HTMLInputElement>(null)
  const [dragging, setDragging] = useState(false)
  const [room, setRoom] = useState<string>(AUTO)
  const [items, setItems] = useState<Item[]>([])
  const itemsRef = useRef<Item[]>([])
  const nextKey = useRef(1)
  const refresh = useInvalidateInspection(inspectionId)

  const update = (key: number, patch: Partial<Item>) => {
    itemsRef.current = itemsRef.current.map((i) => (i.key === key ? { ...i, ...patch } : i))
    setItems(itemsRef.current)
  }
  const remove = (key: number) => {
    itemsRef.current = itemsRef.current.filter((i) => i.key !== key)
    setItems(itemsRef.current)
  }

  async function run(item: Item) {
    const controller = new AbortController()
    update(item.key, { status: 'uploading', progress: 0, error: undefined, controller })
    try {
      await uploadEvidence(inspectionId, item.file, {
        roomId: item.roomId,
        signal: controller.signal,
        onProgress: (p) => update(item.key, { progress: p, status: p >= 1 ? 'checking' : 'uploading' }),
      })
      update(item.key, { status: 'done', progress: 1 })
      refresh()
      setTimeout(() => remove(item.key), 2500)
    } catch (err) {
      if (controller.signal.aborted) remove(item.key)
      else update(item.key, { status: 'failed', error: errorMessage(err) })
    }
    pump()
  }

  function pump() {
    const active = itemsRef.current.filter((i) => i.status === 'uploading' || i.status === 'checking').length
    itemsRef.current
      .filter((i) => i.status === 'queued')
      .slice(0, Math.max(0, PARALLEL - active))
      .forEach((i) => {
        update(i.key, { status: 'uploading' })
        void run(i)
      })
  }

  async function add(list: FileList | null) {
    const files = Array.from(list ?? [])
    if (inputRef.current) inputRef.current.value = ''
    const roomId = room === AUTO ? null : Number(room)
    const added: Item[] = []
    for (const file of files) {
      const kind = kindOf(file)
      const item: Item = { key: nextKey.current++, file, kind: kind ?? 'photo', roomId, progress: 0, status: 'queued' }
      const limitMb = kind === 'video' ? limits.max_video_mb : limits.max_photo_mb
      if (!kind) item.error = 'Not a photo or video we accept'
      else if (file.size > limitMb * 1024 * 1024)
        item.error = `Too large (${formatBytes(file.size)}). ${kind === 'video' ? 'Videos' : 'Photos'} can be up to ${limitMb} MB`
      else if (kind === 'video') {
        const seconds = await videoDuration(file)
        if (seconds !== null && seconds > limits.max_video_seconds + 0.5)
          item.error = `Longer than ${limits.max_video_seconds / 60} minutes. Split it, e.g. one video per floor`
      }
      if (item.error) item.status = 'failed'
      added.push(item)
    }
    itemsRef.current = [...itemsRef.current, ...added]
    setItems(itemsRef.current)
    pump()
  }

  // Warn before leaving the page while files are still uploading.
  const busy = items.some((i) => i.status === 'queued' || i.status === 'uploading' || i.status === 'checking')
  useEffect(() => {
    if (!busy) return
    const warn = (e: BeforeUnloadEvent) => e.preventDefault()
    window.addEventListener('beforeunload', warn)
    return () => window.removeEventListener('beforeunload', warn)
  }, [busy])

  // Cancel uploads if the page is closed.
  useEffect(() => () => itemsRef.current.forEach((i) => i.controller?.abort()), [])

  function onDrop(e: DragEvent) {
    e.preventDefault()
    setDragging(false)
    void add(e.dataTransfer.files)
  }

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <span className="text-muted-foreground">Room for these files:</span>
        <Select value={room} onValueChange={setRoom}>
          <SelectTrigger className="h-9 w-56 bg-card" aria-label="Room for new uploads">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={AUTO}>Let PandaView sort them</SelectItem>
            {rooms.map((r) => (
              <SelectItem key={r.id} value={String(r.id)}>
                {r.name}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      <label
        htmlFor={inputId}
        onDragOver={(e) => {
          e.preventDefault()
          setDragging(true)
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
        className={cn(
          'flex cursor-pointer flex-col items-center justify-center gap-3 rounded-2xl border-2 border-dashed bg-card/60 p-6 text-center transition-colors hover:border-brand/60 hover:bg-brand-soft/40 has-focus-visible:ring-3 has-focus-visible:ring-ring/40 sm:p-8',
          dragging && 'border-brand bg-brand-soft',
        )}
      >
        <span className="flex size-12 items-center justify-center rounded-xl bg-ink text-brand">
          <Upload className="size-5" />
        </span>
        <span>
          <span className="block text-sm font-semibold">Add walkthrough videos and photos</span>
          <span className="mt-1 block text-xs text-muted-foreground">
            Drag files here, or tap to film or choose from your phone. Videos up to {limits.max_video_seconds / 60}{' '}
            minutes and {limits.max_video_mb} MB (MP4, MOV, WebM), photos up to {limits.max_photo_mb} MB.
          </span>
          <span className="mt-1 block text-xs text-muted-foreground">Tip: film in 1080p rather than 4K.</span>
        </span>
        <input
          id={inputId}
          ref={inputRef}
          type="file"
          accept={ACCEPT}
          multiple
          className="sr-only"
          onChange={(e) => void add(e.target.files)}
        />
      </label>

      {items.length > 0 && (
        <ul className="divide-y rounded-2xl border bg-card" aria-label="Uploads">
          {items.map((item) => (
            <UploadRow
              key={item.key}
              item={item}
              roomName={rooms.find((r) => r.id === item.roomId)?.name}
              onCancel={() => (item.controller ? item.controller.abort() : remove(item.key))}
              onRetry={() => {
                update(item.key, { status: 'queued', error: undefined })
                pump()
              }}
              onDismiss={() => remove(item.key)}
            />
          ))}
        </ul>
      )}
    </div>
  )
}

interface UploadRowProps {
  item: Item
  roomName?: string
  onCancel: () => void
  onRetry: () => void
  onDismiss: () => void
}

function UploadRow({ item, roomName, onCancel, onRetry, onDismiss }: UploadRowProps) {
  const Icon = item.kind === 'video' ? FileVideo : ImageIcon
  const pct = Math.round(item.progress * 100)
  // Files rejected before uploading (type, size, length) can't be retried.
  const canRetry = item.status === 'failed' && item.controller !== undefined
  const label: Record<ItemStatus, string> = {
    queued: 'Waiting…',
    uploading: `${pct}%`,
    checking: item.kind === 'video' ? 'Checking video…' : 'Processing…',
    done: 'Uploaded',
    failed: item.error ?? 'Failed',
  }
  return (
    <li className="flex items-center gap-3 p-3">
      <span
        className={cn(
          'flex size-9 shrink-0 items-center justify-center rounded-lg',
          item.status === 'failed' ? 'bg-destructive/10 text-destructive' : 'bg-brand-soft text-brand-strong',
        )}
      >
        <Icon className="size-4" />
      </span>
      <div className="min-w-0 flex-1">
        <div className="flex items-baseline justify-between gap-2">
          <p className="truncate text-sm font-medium">{item.file.name}</p>
          <span className="shrink-0 text-xs text-muted-foreground">
            {formatBytes(item.file.size)}
            {roomName && ` · ${roomName}`}
          </span>
        </div>
        {item.status === 'failed' ? (
          <p className="mt-1 flex items-start gap-1 text-xs text-destructive">
            <CircleAlert className="mt-px size-3.5 shrink-0" />
            {label.failed}
          </p>
        ) : (
          <div className="mt-1.5 flex items-center gap-2">
            <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-muted" role="progressbar" aria-valuenow={pct}>
              <div
                className={cn('h-full rounded-full bg-brand transition-[width]', item.status === 'checking' && 'animate-pulse')}
                style={{ width: `${item.status === 'queued' ? 0 : pct}%` }}
              />
            </div>
            <span className="flex w-28 shrink-0 items-center justify-end gap-1 text-xs text-muted-foreground">
              {item.status === 'checking' && <Loader2 className="size-3 animate-spin" />}
              {item.status === 'done' && <CheckCircle2 className="size-3.5 text-brand-strong" />}
              {label[item.status]}
            </span>
          </div>
        )}
      </div>
      {item.status === 'failed' ? (
        <div className="flex shrink-0 gap-1">
          {canRetry && (
            <Button size="icon-sm" variant="ghost" aria-label={`Retry ${item.file.name}`} onClick={onRetry}>
              <RotateCw />
            </Button>
          )}
          <Button size="icon-sm" variant="ghost" aria-label={`Dismiss ${item.file.name}`} onClick={onDismiss}>
            <X />
          </Button>
        </div>
      ) : (
        item.status !== 'done' && (
          <Button size="icon-sm" variant="ghost" aria-label={`Cancel ${item.file.name}`} onClick={onCancel}>
            <X />
          </Button>
        )
      )}
    </li>
  )
}
