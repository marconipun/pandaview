import { ChevronRight, Hammer } from 'lucide-react'
import { Link } from 'react-router-dom'

import { SeverityBadge } from '@/components/inspections/SeverityBadge'
import { formatDate, formatMoney } from '@/lib/format'
import type { QuoteRequestListItem } from '@/lib/types'
import { cn } from '@/lib/utils'

/** Quote requests as rows; ones waiting for this user are highlighted. */
export function QuoteRequestList({ items, isTrade }: { items: QuoteRequestListItem[]; isTrade: boolean }) {
  return (
    <ul className="grid gap-3 md:grid-cols-2">
      {items.map((r) => (
        <li key={r.id} className="min-w-0">
          <Link
            to={`/quotes/${r.id}`}
            className="flex items-center gap-3 rounded-2xl border bg-card p-4 transition-colors outline-none hover:border-brand/50 focus-visible:ring-3 focus-visible:ring-ring/40"
          >
            <span className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-ink text-brand">
              <Hammer className="size-5" />
            </span>
            <span className="min-w-0 flex-1">
              <span className="flex items-center gap-2">
                <span className="truncate font-medium">{r.item}</span>
                <SeverityBadge severity={r.severity} />
              </span>
              <span className="block truncate text-xs text-muted-foreground">
                {r.property_name} · {r.room_name} · {formatDate(r.created_at)}
              </span>
              <span className="mt-1.5 flex flex-wrap items-center gap-2 text-xs">
                <span
                  className={cn(
                    'rounded-full px-2 py-0.5 font-semibold',
                    r.needs_you ? 'bg-brand text-brand-foreground' : 'bg-muted text-muted-foreground',
                  )}
                >
                  {r.label}
                </span>
                {r.lowest_pence != null && (
                  <span className="text-muted-foreground">
                    {isTrade ? 'Your price' : r.quotes > 1 ? 'From' : 'Price'} {formatMoney(r.lowest_pence)}
                  </span>
                )}
              </span>
            </span>
            <ChevronRight className="size-4 shrink-0 text-muted-foreground" />
          </Link>
        </li>
      ))}
    </ul>
  )
}
