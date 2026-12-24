import { ArrowDown, ArrowUp, Camera, Check, MoreHorizontal, Pencil, Trash2, X } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { toast } from 'sonner'

import { RoomPhotosDialog } from '@/components/photos/RoomPhotosDialog'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { Input } from '@/components/ui/input'
import { errorMessage } from '@/lib/errors'
import { useDeleteRoom, useReorderRooms, useUpdateRoom } from '@/lib/queries'
import { ROOM_KIND_LABELS, type Photo, type Room } from '@/lib/types'

import { RoomKindIcon } from './RoomKindIcon'
import { RoomKindSelect } from './RoomKindSelect'

interface RoomListProps {
  propertyId: number
  rooms: Room[]
  /** All the property's photos; each row shows those of its room. */
  photos: Photo[]
  /** Managers can edit; landlords see a read-only list. */
  editable: boolean
}

export function RoomList({ propertyId, rooms, photos, editable }: RoomListProps) {
  const reorder = useReorderRooms(propertyId)

  function move(index: number, delta: -1 | 1) {
    const ids = rooms.map((r) => r.id)
    const target = index + delta
    ;[ids[index], ids[target]] = [ids[target], ids[index]]
    reorder.mutate(ids, { onError: (err) => toast.error(errorMessage(err)) })
  }

  return (
    <ol className="divide-y rounded-2xl border bg-card">
      {rooms.map((room, i) => (
        <RoomRow
          key={room.id}
          propertyId={propertyId}
          room={room}
          photos={photos.filter((p) => p.room_id === room.id)}
          editable={editable}
          canMoveUp={i > 0}
          canMoveDown={i < rooms.length - 1}
          onMove={(d) => move(i, d)}
        />
      ))}
    </ol>
  )
}

interface RoomRowProps {
  propertyId: number
  room: Room
  photos: Photo[]
  editable: boolean
  canMoveUp: boolean
  canMoveDown: boolean
  onMove: (delta: -1 | 1) => void
}

function RoomRow({ propertyId, room, photos, editable, canMoveUp, canMoveDown, onMove }: RoomRowProps) {
  const [editing, setEditing] = useState(false)
  const [name, setName] = useState(room.name)
  const [kind, setKind] = useState(room.kind)
  const update = useUpdateRoom()
  const remove = useDeleteRoom()

  function startEdit() {
    setName(room.name)
    setKind(room.kind)
    setEditing(true)
  }

  async function save(e: FormEvent) {
    e.preventDefault()
    try {
      await update.mutateAsync({ id: room.id, name: name.trim(), kind })
      setEditing(false)
      toast.success('Room updated')
    } catch (err) {
      toast.error(errorMessage(err))
    }
  }

  async function handleDelete() {
    try {
      await remove.mutateAsync(room.id)
      toast.success(`${room.name} removed`)
    } catch (err) {
      toast.error(errorMessage(err))
    }
  }

  if (editing) {
    return (
      <li className="p-3">
        <form onSubmit={save} className="flex flex-col gap-2 sm:flex-row sm:items-center">
          <Input
            autoFocus
            required
            maxLength={80}
            aria-label="Room name"
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="sm:flex-1"
          />
          <RoomKindSelect value={kind} onChange={setKind} className="sm:w-48" />
          <div className="flex gap-1">
            <Button type="submit" size="icon" aria-label="Save room" disabled={update.isPending}>
              <Check />
            </Button>
            <Button type="button" size="icon" variant="ghost" aria-label="Cancel" onClick={() => setEditing(false)}>
              <X />
            </Button>
          </div>
        </form>
      </li>
    )
  }

  return (
    <li className="group flex items-center gap-3 px-3 py-2.5">
      {/* Room thumbnail (first photo) or type icon; opens the room's photos. */}
      <RoomPhotosDialog
        propertyId={propertyId}
        room={room}
        photos={photos}
        editable={editable}
        trigger={
          <button
            type="button"
            aria-label={`${room.name} photos`}
            className="relative flex size-11 shrink-0 items-center justify-center overflow-hidden rounded-lg bg-brand-soft text-brand-strong outline-none focus-visible:ring-3 focus-visible:ring-ring/50"
          >
            {photos[0] ? (
              <img src={photos[0].thumb_url} alt="" loading="lazy" className="size-full object-cover" />
            ) : (
              <RoomKindIcon kind={room.kind} className="size-4" />
            )}
          </button>
        }
      />
      <div className="min-w-0 flex-1">
        <p className="truncate font-medium">{room.name}</p>
        <p className="text-xs text-muted-foreground">
          {ROOM_KIND_LABELS[room.kind]}
          {photos.length > 0 && ` · ${photos.length} photo${photos.length === 1 ? '' : 's'}`}
        </p>
      </div>
      <RoomPhotosDialog
        propertyId={propertyId}
        room={room}
        photos={photos}
        editable={editable}
        trigger={
          // On phones the thumbnail opens the photos, so this button only shows on wider screens.
          <Button
            size="icon-sm"
            variant="ghost"
            className="hidden sm:inline-flex"
            aria-label={editable ? `Add photos of ${room.name}` : `View photos of ${room.name}`}
          >
            <Camera />
          </Button>
        }
      />
      {editable && (
        // Phones: one menu button per row, so each action is easy to tap.
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button size="icon" variant="ghost" className="sm:hidden" aria-label={`Actions for ${room.name}`}>
              <MoreHorizontal />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" className="w-48">
            <DropdownMenuItem disabled={!canMoveUp} onSelect={() => onMove(-1)}>
              <ArrowUp />
              Move up
            </DropdownMenuItem>
            <DropdownMenuItem disabled={!canMoveDown} onSelect={() => onMove(1)}>
              <ArrowDown />
              Move down
            </DropdownMenuItem>
            <DropdownMenuItem onSelect={startEdit}>
              <Pencil />
              Rename
            </DropdownMenuItem>
            <DropdownMenuSeparator />
            <DropdownMenuItem variant="destructive" disabled={remove.isPending} onSelect={handleDelete}>
              <Trash2 />
              Delete
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      )}
      {editable && (
        <div className="hidden items-center gap-0.5 sm:flex sm:opacity-60 sm:transition-opacity sm:group-hover:opacity-100 sm:focus-within:opacity-100">
          <Button size="icon-sm" variant="ghost" aria-label={`Move ${room.name} up`} disabled={!canMoveUp} onClick={() => onMove(-1)}>
            <ArrowUp />
          </Button>
          <Button size="icon-sm" variant="ghost" aria-label={`Move ${room.name} down`} disabled={!canMoveDown} onClick={() => onMove(1)}>
            <ArrowDown />
          </Button>
          <Button size="icon-sm" variant="ghost" aria-label={`Rename ${room.name}`} onClick={startEdit}>
            <Pencil />
          </Button>
          <Button
            size="icon-sm"
            variant="ghost"
            aria-label={`Delete ${room.name}`}
            className="hover:bg-destructive/10 hover:text-destructive"
            disabled={remove.isPending}
            onClick={handleDelete}
          >
            <Trash2 />
          </Button>
        </div>
      )}
    </li>
  )
}
