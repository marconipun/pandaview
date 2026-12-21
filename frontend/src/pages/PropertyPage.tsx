import { Camera, ClipboardList, DoorOpen, MapPin, Pencil, Play, Trash2, UserRound } from 'lucide-react'
import { useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { toast } from 'sonner'

import { ConfirmDialog } from '@/components/common/ConfirmDialog'
import { EmptyState } from '@/components/common/EmptyState'
import { ErrorState } from '@/components/common/ErrorState'
import { PageHeader } from '@/components/common/PageHeader'
import { InspectionList } from '@/components/inspections/InspectionList'
import { StartInspectionDialog } from '@/components/inspections/StartInspectionDialog'
import { AppShell } from '@/components/layout/AppShell'
import { PhotoDropzone } from '@/components/photos/PhotoDropzone'
import { PhotoGallery } from '@/components/photos/PhotoGallery'
import { PhotoViewer } from '@/components/photos/PhotoViewer'
import { AddRoomForm } from '@/components/properties/AddRoomForm'
import { PropertyFormDialog } from '@/components/properties/PropertyFormDialog'
import { RoomList } from '@/components/properties/RoomList'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { useAuth } from '@/lib/auth'
import { errorMessage } from '@/lib/errors'
import { useDeleteProperty, useProperty, useUpdateProperty, useUploadPhotos } from '@/lib/queries'

export function PropertyPage() {
  const id = Number(useParams().id)
  const { user } = useAuth()
  const isManager = user?.role === 'manager'
  const { data: property, isPending, error, refetch } = useProperty(id)
  const update = useUpdateProperty(id)
  const remove = useDeleteProperty(id)
  const upload = useUploadPhotos(id)
  const [coverOpen, setCoverOpen] = useState<number | null>(null)
  const navigate = useNavigate()

  if (isPending) {
    return (
      <AppShell>
        <Skeleton className="h-10 w-72" />
        <Skeleton className="mt-8 h-64 rounded-2xl" />
      </AppShell>
    )
  }
  if (error) {
    return (
      <AppShell>
        <ErrorState error={error} onRetry={() => refetch()} />
      </AppShell>
    )
  }

  const propertyPhotos = property.photos.filter((p) => p.room_id === null)
  const roomPhotoCount = property.photos.length - propertyPhotos.length

  async function handleUpload(files: File[]) {
    try {
      const added = await upload.mutateAsync({ files })
      toast.success(`${added.length} photo${added.length === 1 ? '' : 's'} added`)
    } catch (err) {
      toast.error(errorMessage(err))
    }
  }

  const actions = isManager && (
    <>
      <PropertyFormDialog
        title="Edit property"
        submitLabel="Save changes"
        initial={{ name: property.name, address: property.address, landlord_id: property.landlord?.id ?? null }}
        trigger={
          <Button variant="outline">
            <Pencil />
            Edit
          </Button>
        }
        onSubmit={async (v) => {
          await update.mutateAsync({
            name: v.name,
            address: v.address,
            ...(v.landlord_id ? { landlord_id: v.landlord_id } : { clear_landlord: true }),
          })
          toast.success('Property updated')
        }}
      />
      <StartInspectionDialog
        propertyId={id}
        trigger={
          <Button>
            <Play />
            Start inspection
          </Button>
        }
      />
    </>
  )

  return (
    <AppShell>
      {property.cover && (
        <button
          type="button"
          onClick={() => setCoverOpen(0)}
          aria-label="View cover photo"
          className="group relative mb-8 block h-48 w-full overflow-hidden rounded-3xl bg-ink outline-none focus-visible:ring-3 focus-visible:ring-ring/50 sm:h-72"
        >
          <img
            src={property.cover.url}
            alt={`${property.name}`}
            className="size-full object-cover transition-transform duration-700 group-hover:scale-[1.02]"
          />
          <div className="absolute inset-0 bg-gradient-to-t from-ink/70 via-transparent to-transparent" />
          <span className="absolute bottom-3 left-4 inline-flex items-center gap-1.5 rounded-full bg-black/50 px-3 py-1 text-xs font-medium text-white backdrop-blur">
            <Camera className="size-3.5" />
            {property.photos.length} photo{property.photos.length === 1 ? '' : 's'}
          </span>
        </button>
      )}
      <PhotoViewer
        photos={[property.cover].filter((p) => p !== null)}
        index={coverOpen}
        onIndexChange={setCoverOpen}
        title={property.name}
      />
      <PageHeader
        back={{ to: '/properties', label: 'All properties' }}
        title={property.name}
        description={
          <span className="flex flex-wrap items-center gap-x-4 gap-y-1">
            <span className="inline-flex items-center gap-1.5">
              <MapPin className="size-4 text-brand-strong" />
              {property.address}
            </span>
            <span className="inline-flex items-center gap-1.5">
              <UserRound className="size-4 text-brand-strong" />
              {property.landlord ? `Landlord: ${property.landlord.name}` : 'No landlord linked'}
            </span>
          </span>
        }
        actions={actions}
      />

      <div className="mt-8 grid gap-8 lg:grid-cols-[1.2fr_1fr]">
        <section>
          <div className="mb-3 flex items-baseline justify-between">
            <h2 className="text-lg font-semibold">Rooms</h2>
            <span className="text-sm text-muted-foreground">{property.rooms.length} total</span>
          </div>
          {property.rooms.length > 0 ? (
            <RoomList propertyId={id} rooms={property.rooms} photos={property.photos} editable={isManager} />
          ) : (
            <EmptyState
              icon={DoorOpen}
              title="No rooms yet"
              description="Rooms let PandaView sort photos and findings."
            />
          )}
          {isManager && (
            <div className="mt-3">
              <AddRoomForm propertyId={id} />
            </div>
          )}
        </section>

        <div className="flex flex-col gap-8">
          <section>
            <div className="mb-3 flex items-baseline justify-between">
              <h2 className="text-lg font-semibold">Property photos</h2>
              <span className="text-sm text-muted-foreground">
                {propertyPhotos.length} general{roomPhotoCount > 0 && ` · ${roomPhotoCount} in rooms`}
              </span>
            </div>
            {propertyPhotos.length > 0 && (
              <PhotoGallery photos={propertyPhotos} title={property.name} editable={isManager} className="mb-3" />
            )}
            {isManager ? (
              <PhotoDropzone
                onFiles={handleUpload}
                busy={upload.isPending}
                compact={propertyPhotos.length > 0}
                label={propertyPhotos.length ? 'Add more photos' : 'Add photos of the property'}
                hint="Outside, entrance, garden… Room photos go on each room (camera button)."
              />
            ) : (
              propertyPhotos.length === 0 && <p className="text-sm text-muted-foreground">No general photos yet.</p>
            )}
          </section>

          <section>
            <div className="mb-3 flex items-baseline justify-between">
              <h2 className="text-lg font-semibold">Inspections</h2>
              <span className="text-sm text-muted-foreground">{property.inspections.length} total</span>
            </div>
            {property.inspections.length > 0 ? (
              <InspectionList inspections={property.inspections} />
            ) : (
              <EmptyState
                icon={ClipboardList}
                title="No inspections yet"
                description={isManager ? 'Start a check-in to record the property’s condition.' : undefined}
              />
            )}
          </section>
        </div>
      </div>

      {isManager && (
        <div className="mt-12 flex flex-col items-start justify-between gap-3 rounded-2xl border border-destructive/20 p-5 sm:flex-row sm:items-center">
          <div>
            <h2 className="font-semibold">Delete this property</h2>
            <p className="text-sm text-muted-foreground">Removes its rooms and inspections. This can’t be undone.</p>
          </div>
          <ConfirmDialog
            title={`Delete ${property.name}?`}
            description="This removes the property, its rooms and all its inspections. It can’t be undone."
            confirmLabel="Delete property"
            trigger={
              <Button variant="destructive">
                <Trash2 />
                Delete property
              </Button>
            }
            onConfirm={async () => {
              await remove.mutateAsync()
              toast.success(`${property.name} deleted`)
              navigate('/properties')
            }}
          />
        </div>
      )}
    </AppShell>
  )
}
