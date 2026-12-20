import type { ReactNode } from 'react'
import { toast } from 'sonner'

import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog'
import { errorMessage } from '@/lib/errors'
import { useUploadPhotos } from '@/lib/queries'
import type { Photo, Room } from '@/lib/types'

import { PhotoDropzone } from './PhotoDropzone'
import { PhotoGallery } from './PhotoGallery'

interface RoomPhotosDialogProps {
  propertyId: number
  room: Room
  photos: Photo[]
  editable: boolean
  trigger: ReactNode
}

export function RoomPhotosDialog({ propertyId, room, photos, editable, trigger }: RoomPhotosDialogProps) {
  const upload = useUploadPhotos(propertyId)

  async function handleFiles(files: File[]) {
    try {
      const added = await upload.mutateAsync({ files, roomId: room.id })
      toast.success(`${added.length} photo${added.length === 1 ? '' : 's'} added to ${room.name}`)
    } catch (err) {
      toast.error(errorMessage(err))
    }
  }

  return (
    <Dialog>
      <DialogTrigger asChild>{trigger}</DialogTrigger>
      <DialogContent className="max-h-[90svh] overflow-y-auto sm:max-w-2xl">
        <DialogHeader>
          <DialogTitle className="font-heading text-xl">{room.name}</DialogTitle>
          <DialogDescription>
            Reference photos of how this room looks. Later inspections are compared with these.
          </DialogDescription>
        </DialogHeader>
        {photos.length > 0 ? (
          <PhotoGallery photos={photos} title={room.name} editable={editable} />
        ) : (
          !editable && <p className="py-6 text-center text-sm text-muted-foreground">No photos of this room yet.</p>
        )}
        {editable && (
          <PhotoDropzone
            onFiles={handleFiles}
            busy={upload.isPending}
            label={photos.length ? 'Add more photos' : `Add photos of the ${room.name.toLowerCase()}`}
            compact={photos.length > 0}
          />
        )}
      </DialogContent>
    </Dialog>
  )
}
