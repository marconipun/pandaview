import { Mail, Phone, Star } from 'lucide-react'

import { Button } from '@/components/ui/button'
import { FINDING_STATUS_LABELS, type FindingStatus, type QuoteStatus, type Trade } from '@/lib/types'
import { cn } from '@/lib/utils'

const FINDING_STYLE: Record<FindingStatus, string> = {
  open: 'bg-muted text-muted-foreground',
  quote_requested: 'bg-warning/18 text-[oklch(0.45_0.12_70)]',
  quote_accepted: 'bg-brand-soft text-brand-strong',
  resolved: 'bg-ink text-brand',
}

export function FindingStatusBadge({ status, className }: { status: FindingStatus; className?: string }) {
  return (
    <span className={cn('rounded-full px-2 py-0.5 text-[11px] font-semibold whitespace-nowrap', FINDING_STYLE[status], className)}>
      {FINDING_STATUS_LABELS[status]}
    </span>
  )
}

const QUOTE_STYLE: Record<QuoteStatus, string> = {
  submitted: 'bg-muted text-muted-foreground',
  withdrawn: 'bg-muted text-muted-foreground',
  accepted: 'bg-brand text-brand-foreground',
  declined: 'bg-muted text-muted-foreground',
}
const QUOTE_LABEL: Record<QuoteStatus, string> = {
  submitted: 'Sent',
  withdrawn: 'Withdrawn',
  accepted: 'Accepted',
  declined: 'Not chosen',
}

export function QuoteStatusBadge({ status }: { status: QuoteStatus }) {
  return (
    <span className={cn('rounded-full px-2 py-0.5 text-[11px] font-semibold whitespace-nowrap', QUOTE_STYLE[status])}>
      {QUOTE_LABEL[status]}
    </span>
  )
}

export function RecommendedBadge() {
  return (
    <span className="inline-flex items-center gap-1 rounded-full bg-ink px-2 py-0.5 text-[11px] font-semibold text-brand">
      <Star className="size-3 fill-current" />
      Recommended
    </span>
  )
}

/** Tap to call or email. */
export function ContactButtons({ person, className }: { person: Trade; className?: string }) {
  if (!person.phone && !person.email) return null
  return (
    <div className={cn('flex flex-wrap gap-2', className)}>
      {person.phone && (
        <Button variant="outline" size="sm" asChild>
          <a href={`tel:${person.phone.replace(/\s/g, '')}`}>
            <Phone />
            {person.phone}
          </a>
        </Button>
      )}
      {person.email && (
        <Button variant="outline" size="sm" asChild>
          <a href={`mailto:${person.email}`}>
            <Mail />
            Email
          </a>
        </Button>
      )}
    </div>
  )
}
