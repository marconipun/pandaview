import { ChevronLeft, ChevronRight, Star, Trash2 } from 'lucide-react'
import { useEffect } from 'react'

import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogDescription, DialogTitle } from '@/components/ui/dialog'
import type { Photo } from '@/lib/types'

interface PhotoViewerProps {
  photos: Photo[]
  index: number | null
  onIndexChange: (index: number | null) => void
  title: string
  /** Manager actions; leave out for read-only viewers. */
  onSetCover?: (photo: Photo) => void
  onDelete?: (photo: Photo) => void
  busy?: boolean
}

/** Full-size photo with previous / next and optional actions. */
export function PhotoViewer({ photos, index, onIndexChange, title, onSetCover, onDelete, busy }: PhotoViewerProps) {
  const open = index !== null && index < photos.length
  const photo = open ? photos[index] : null
  const count = photos.length

  useEffect(() => {
    if (!open) return
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'ArrowRight') onIndexChange((index + 1) % count)
      if (e.key === 'ArrowLeft') onIndexChange((index - 1 + count) % count)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [open, index, count, onIndexChange])

  return (
    <Dialog open={open} onOpenChange={(o) => !o && onIndexChange(null)}>
      <DialogContent className="max-w-[calc(100%-1rem)] gap-0 overflow-hidden bg-ink p-0 text-white ring-white/10 sm:max-w-5xl">
        <DialogTitle className="sr-only">{title}</DialogTitle>
        <DialogDescription className="sr-only">
          Photo {open ? index + 1 : 0} of {count}
        </DialogDescription>
        {photo && (
          <>
            <div className="relative flex items-center justify-center bg-black">
              <img
                src={photo.url}
                alt={`${title}, photo ${index! + 1}`}
                className="max-h-[75svh] w-full object-contain"
                width={photo.width}
                height={photo.height}
              />
              {count > 1 && (
                <>
                  <Button
                    size="icon"
                    variant="secondary"
                    aria-label="Previous photo"
                    className="absolute left-3 rounded-full bg-black/50 text-white hover:bg-black/70"
                    onClick={() => onIndexChange((index! - 1 + count) % count)}
                  >
                    <ChevronLeft />
                  </Button>
                  <Button
                    size="icon"
                    variant="secondary"
                    aria-label="Next photo"
                    className="absolute right-3 rounded-full bg-black/50 text-white hover:bg-black/70"
                    onClick={() => onIndexChange((index! + 1) % count)}
                  >
                    <ChevronRight />
                  </Button>
                </>
              )}
            </div>
            <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-3">
              <span className="text-sm text-white/70">
                {title} · {index! + 1} / {count}
                {photo.is_cover && (
                  <span className="ml-2 rounded-full bg-brand px-2 py-0.5 text-xs font-medium text-brand-foreground">
                    Cover
                  </span>
                )}
              </span>
              {(onSetCover || onDelete) && (
                <div className="flex gap-2">
                  {onSetCover && !photo.is_cover && (
                    <Button size="sm" variant="secondary" disabled={busy} onClick={() => onSetCover(photo)}>
                      <Star />
                      Make cover
                    </Button>
                  )}
                  {onDelete && (
                    <Button size="sm" variant="destructive" disabled={busy} onClick={() => onDelete(photo)}>
                      <Trash2 />
                      Delete
                    </Button>
                  )}
                </div>
              )}
            </div>
          </>
        )}
      </DialogContent>
    </Dialog>
  )
}
