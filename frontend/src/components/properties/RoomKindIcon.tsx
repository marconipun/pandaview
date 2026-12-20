import {
  Bath,
  BedDouble,
  CookingPot,
  DoorOpen,
  Shirt,
  Sofa,
  Square,
  Trees,
  UtensilsCrossed,
  type LucideIcon,
} from 'lucide-react'

import type { RoomKind } from '@/lib/types'

const ROOM_ICONS: Record<RoomKind, LucideIcon> = {
  hallway: DoorOpen,
  living: Sofa,
  kitchen: CookingPot,
  dining: UtensilsCrossed,
  bedroom: BedDouble,
  bathroom: Bath,
  utility: Shirt,
  exterior: Trees,
  other: Square,
}

export function RoomKindIcon({ kind, className }: { kind: RoomKind; className?: string }) {
  const Icon = ROOM_ICONS[kind]
  return <Icon className={className} />
}
