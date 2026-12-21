import { ArrowUpRight, Camera, DoorOpen, MapPin, UserRound } from 'lucide-react'
import { Link } from 'react-router-dom'

import { InspectionStatusBadge } from '@/components/inspections/InspectionStatusBadge'
import { formatDate } from '@/lib/format'
import { INSPECTION_TYPE_LABELS, type PropertyListItem } from '@/lib/types'

export function PropertyCard({ property }: { property: PropertyListItem }) {
  const latest = property.latest_inspection
  return (
    <Link
      to={`/properties/${property.id}`}
      className="group flex flex-col overflow-hidden rounded-2xl border bg-card shadow-xs transition-all outline-none hover:-translate-y-0.5 hover:border-brand/40 hover:shadow-md focus-visible:ring-3 focus-visible:ring-ring/40"
    >
      {/* Header: the cover photo with a dark fade, or a black strip when there is none. */}
      <div
        className={`relative flex flex-col justify-end overflow-hidden bg-ink px-5 py-4 text-ink-foreground ${property.cover ? 'min-h-40' : ''}`}
      >
        {property.cover ? (
          <>
            <img
              src={property.cover.thumb_url}
              alt=""
              loading="lazy"
              className="absolute inset-0 size-full object-cover object-[center_70%] transition-transform duration-500 group-hover:scale-105"
            />
            <div className="absolute inset-0 bg-gradient-to-t from-ink/95 via-ink/30 to-ink/0" />
          </>
        ) : (
          <div className="pointer-events-none absolute -top-8 -right-8 size-24 rounded-full bg-brand/25 blur-2xl" />
        )}
        <div className="relative flex items-start justify-between gap-3">
          <h3 className="font-heading text-lg leading-snug font-semibold text-white">{property.name}</h3>
          <ArrowUpRight className="size-5 shrink-0 text-white/40 transition-all group-hover:-translate-y-0.5 group-hover:translate-x-0.5 group-hover:text-brand" />
        </div>
        <p className="relative mt-1 flex items-center gap-1.5 text-sm text-white/60">
          <MapPin className="size-3.5 shrink-0" />
          <span className="truncate">{property.address}</span>
        </p>
      </div>

      <div className="flex flex-1 flex-col gap-3 p-5">
        <div className="flex flex-wrap gap-x-4 gap-y-1 text-sm text-muted-foreground">
          <span className="inline-flex items-center gap-1.5">
            <DoorOpen className="size-4 text-brand-strong" />
            {property.room_count} {property.room_count === 1 ? 'room' : 'rooms'}
          </span>
          <span className="inline-flex items-center gap-1.5">
            <Camera className="size-4 text-brand-strong" />
            {property.photo_count} {property.photo_count === 1 ? 'photo' : 'photos'}
          </span>
          <span className="inline-flex items-center gap-1.5">
            <UserRound className="size-4 text-brand-strong" />
            {property.landlord ? property.landlord.name : 'No landlord linked'}
          </span>
        </div>
        <div className="mt-auto flex items-center justify-between gap-2 border-t pt-3 text-sm">
          {latest ? (
            <>
              <span className="text-muted-foreground">
                {INSPECTION_TYPE_LABELS[latest.type]} · {formatDate(latest.created_at)}
              </span>
              <InspectionStatusBadge status={latest.status} />
            </>
          ) : (
            <span className="text-muted-foreground">No inspections yet</span>
          )}
        </div>
      </div>
    </Link>
  )
}
