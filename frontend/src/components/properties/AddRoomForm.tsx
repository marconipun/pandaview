import { Plus } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { toast } from 'sonner'

import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { errorMessage } from '@/lib/errors'
import { useAddRoom } from '@/lib/queries'
import type { RoomKind } from '@/lib/types'

import { RoomKindSelect } from './RoomKindSelect'

export function AddRoomForm({ propertyId }: { propertyId: number }) {
  const [name, setName] = useState('')
  const [kind, setKind] = useState<RoomKind>('bedroom')
  const add = useAddRoom(propertyId)

  async function handleSubmit(e: FormEvent) {
    e.preventDefault()
    try {
      await add.mutateAsync({ name: name.trim(), kind })
      toast.success(`${name.trim()} added`)
      setName('')
    } catch (err) {
      toast.error(errorMessage(err))
    }
  }

  return (
    <form onSubmit={handleSubmit} className="flex flex-col gap-2 sm:flex-row">
      <Input
        required
        maxLength={80}
        placeholder="New room, e.g. Bedroom 2"
        aria-label="New room name"
        value={name}
        onChange={(e) => setName(e.target.value)}
        className="sm:flex-1"
      />
      <RoomKindSelect value={kind} onChange={setKind} className="sm:w-48" />
      <Button type="submit" disabled={add.isPending}>
        <Plus />
        Add room
      </Button>
    </form>
  )
}
