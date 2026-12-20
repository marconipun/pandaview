import { Star } from 'lucide-react'
import { useState } from 'react'
import { toast } from 'sonner'

import { errorMessage } from '@/lib/errors'
import { useDeletePhoto, useSetCoverPhoto } from '@/lib/queries'
import type { Photo } from '@/lib/types'
import { cn } from '@/lib/utils'

import { PhotoViewer } from './PhotoViewer'

interface PhotoGalleryProps {
  photos: Photo[]
  title: string
  editable: boolean
  className?: string
}

/** Thumbnail grid; click a photo to see it full size. */
export function PhotoGallery({ photos, title, editable, className }: PhotoGalleryProps) {
  const [open, setOpen] = useState<number | null>(null)
  const setCover = useSetCoverPhoto()
  const remove = useDeletePhoto()

  async function handleSetCover(photo: Photo) {
    try {
      await setCover.mutateAsync(photo.id)
      toast.success('Cover photo updated')
    } catch (err) {
      toast.error(errorMessage(err))
    }
  }

  async function handleDelete(photo: Photo) {
    try {
      await remove.mutateAsync(photo.id)
      toast.success('Photo deleted')
      setOpen(null)
    } catch (err) {
      toast.error(errorMessage(err))
    }
  }

  return (
    <>
      <ul className={cn('grid grid-cols-3 gap-2 sm:grid-cols-4', className)}>
        {photos.map((p, i) => (
          <li key={p.id}>
            <button
              type="button"
              onClick={() => setOpen(i)}
              className="group relative block aspect-square w-full overflow-hidden rounded-xl bg-muted outline-none focus-visible:ring-3 focus-visible:ring-ring/50"
              aria-label={`Open ${title} photo ${i + 1}`}
            >
              <img
                src={p.thumb_url}
                alt=""
                loading="lazy"
                className="size-full object-cover transition-transform duration-300 group-hover:scale-105"
              />
              {p.is_cover && (
                <span className="absolute top-1.5 left-1.5 inline-flex items-center gap-1 rounded-full bg-ink/80 px-1.5 py-0.5 text-[10px] font-medium text-white backdrop-blur">
                  <Star className="size-3 fill-brand text-brand" />
                  Cover
                </span>
              )}
            </button>
          </li>
        ))}
      </ul>
      <PhotoViewer
        photos={photos}
        index={open}
        onIndexChange={setOpen}
        title={title}
        onSetCover={editable ? handleSetCover : undefined}
        onDelete={editable ? handleDelete : undefined}
        busy={setCover.isPending || remove.isPending}
      />
    </>
  )
}
