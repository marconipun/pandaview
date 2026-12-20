import { ChevronRight } from 'lucide-react'
import { Link } from 'react-router-dom'

import { formatDate } from '@/lib/format'
import { INSPECTION_TYPE_LABELS, type Inspection } from '@/lib/types'

import { InspectionStatusBadge } from './InspectionStatusBadge'

export function InspectionList({ inspections }: { inspections: Inspection[] }) {
  return (
    <ul className="divide-y rounded-2xl border bg-card">
      {inspections.map((i) => (
        <li key={i.id}>
          <Link
            to={`/inspections/${i.id}`}
            className="group flex items-center gap-3 px-4 py-3 transition-colors outline-none hover:bg-muted/60 focus-visible:bg-muted"
          >
            <div className="min-w-0 flex-1">
              <p className="font-medium">{INSPECTION_TYPE_LABELS[i.type]} inspection</p>
              <p className="text-xs text-muted-foreground">Started {formatDate(i.created_at)}</p>
            </div>
            <InspectionStatusBadge status={i.status} />
            <ChevronRight className="size-4 text-muted-foreground transition-transform group-hover:translate-x-0.5" />
          </Link>
        </li>
      ))}
    </ul>
  )
}
