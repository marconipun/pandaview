import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { ROOM_KIND_LABELS, type RoomKind } from '@/lib/types'

import { RoomKindIcon } from './RoomKindIcon'

interface RoomKindSelectProps {
  id?: string
  value: RoomKind
  onChange: (kind: RoomKind) => void
  className?: string
}

export function RoomKindSelect({ id, value, onChange, className }: RoomKindSelectProps) {
  return (
    <Select value={value} onValueChange={(v) => onChange(v as RoomKind)}>
      <SelectTrigger id={id} className={className} aria-label="Room type">
        <SelectValue />
      </SelectTrigger>
      <SelectContent>
        {(Object.keys(ROOM_KIND_LABELS) as RoomKind[]).map((k) => (
          <SelectItem key={k} value={k}>
            <RoomKindIcon kind={k} className="size-4 text-muted-foreground" />
            {ROOM_KIND_LABELS[k]}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  )
}
