import { X } from 'lucide-react'
import { useEffect, useMemo } from 'react'

/** Previews of photos chosen but not uploaded yet (e.g. in the add-property form). */
export function PendingPhotos({ files, onRemove }: { files: File[]; onRemove: (index: number) => void }) {
  const urls = useMemo(() => files.map((f) => URL.createObjectURL(f)), [files])
  useEffect(() => () => urls.forEach((u) => URL.revokeObjectURL(u)), [urls])

  if (files.length === 0) return null
  return (
    <ul className="grid grid-cols-4 gap-2">
      {files.map((f, i) => (
        <li key={`${f.name}-${i}`} className="relative aspect-square overflow-hidden rounded-lg bg-muted">
          {/* HEIC can't be previewed by most browsers; show the name instead. */}
          <img src={urls[i]} alt={f.name} className="size-full object-cover" onError={(e) => (e.currentTarget.style.display = 'none')} />
          <span className="absolute inset-x-0 bottom-0 truncate bg-black/50 px-1 text-[10px] text-white">{f.name}</span>
          <button
            type="button"
            onClick={() => onRemove(i)}
            aria-label={`Remove ${f.name}`}
            className="absolute top-1 right-1 flex size-5 items-center justify-center rounded-full bg-black/60 text-white hover:bg-black/80"
          >
            <X className="size-3" />
          </button>
        </li>
      ))}
    </ul>
  )
}
