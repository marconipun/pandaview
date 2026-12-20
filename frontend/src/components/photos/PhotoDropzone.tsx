import { ImagePlus, Loader2 } from 'lucide-react'
import { useId, useRef, useState, type DragEvent } from 'react'

import { cn } from '@/lib/utils'

const ACCEPT = 'image/jpeg,image/png,image/webp,image/heic,image/heif,.heic,.heif'

interface PhotoDropzoneProps {
  onFiles: (files: File[]) => void
  busy?: boolean
  label?: string
  hint?: string
  /** Smaller, single-line version for tight spaces. */
  compact?: boolean
  className?: string
}

/** Click to choose (on phones this also offers the camera) or drag photos in. */
export function PhotoDropzone({
  onFiles,
  busy = false,
  label = 'Add photos',
  hint = 'Drag photos here, or click to choose. JPEG, PNG, WebP or HEIC, up to 15 MB each.',
  compact = false,
  className,
}: PhotoDropzoneProps) {
  const inputId = useId()
  const inputRef = useRef<HTMLInputElement>(null)
  const [dragging, setDragging] = useState(false)

  function pick(list: FileList | null) {
    const files = Array.from(list ?? [])
    if (files.length) onFiles(files)
    if (inputRef.current) inputRef.current.value = '' // allow choosing the same file again
  }

  function onDrop(e: DragEvent) {
    e.preventDefault()
    setDragging(false)
    if (!busy) pick(e.dataTransfer.files)
  }

  return (
    <label
      htmlFor={inputId}
      onDragOver={(e) => {
        e.preventDefault()
        setDragging(true)
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={onDrop}
      className={cn(
        'flex cursor-pointer items-center gap-3 rounded-2xl border-2 border-dashed bg-card/60 text-left transition-colors hover:border-brand/60 hover:bg-brand-soft/40 has-focus-visible:ring-3 has-focus-visible:ring-ring/40',
        compact ? 'p-3' : 'flex-col justify-center p-6 text-center sm:p-8',
        dragging && 'border-brand bg-brand-soft',
        busy && 'pointer-events-none opacity-70',
        className,
      )}
    >
      <span
        className={cn(
          'flex shrink-0 items-center justify-center rounded-xl bg-ink text-brand',
          compact ? 'size-9' : 'size-12',
        )}
      >
        {busy ? <Loader2 className="size-5 animate-spin" /> : <ImagePlus className="size-5" />}
      </span>
      <span>
        <span className="block text-sm font-semibold">{busy ? 'Uploading…' : label}</span>
        {!compact && <span className="mt-1 block text-xs text-muted-foreground">{hint}</span>}
      </span>
      <input
        id={inputId}
        ref={inputRef}
        type="file"
        accept={ACCEPT}
        multiple
        disabled={busy}
        className="sr-only"
        onChange={(e) => pick(e.target.files)}
      />
    </label>
  )
}
