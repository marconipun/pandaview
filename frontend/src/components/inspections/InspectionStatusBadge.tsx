import { cn } from '@/lib/utils'
import { INSPECTION_STATUS_LABELS, type InspectionStatus } from '@/lib/types'

const STYLES: Record<InspectionStatus, string> = {
  draft: 'bg-muted text-muted-foreground',
  in_progress: 'bg-warning/15 text-[oklch(0.45_0.12_70)]',
  in_review: 'bg-ink text-ink-foreground',
  completed: 'bg-brand-soft text-[oklch(0.4_0.12_150)]',
}

const DOTS: Record<InspectionStatus, string> = {
  draft: 'bg-muted-foreground/50',
  in_progress: 'bg-warning',
  in_review: 'bg-brand',
  completed: 'bg-brand',
}

export function InspectionStatusBadge({ status, className }: { status: InspectionStatus; className?: string }) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium whitespace-nowrap',
        STYLES[status],
        className,
      )}
    >
      <span className={cn('size-1.5 rounded-full', DOTS[status])} />
      {INSPECTION_STATUS_LABELS[status]}
    </span>
  )
}
