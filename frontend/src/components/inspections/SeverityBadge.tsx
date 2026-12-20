import { SEVERITY_LABELS, type Severity } from '@/lib/types'
import { cn } from '@/lib/utils'

const STYLES: Record<Severity, string> = {
  urgent: 'bg-destructive text-white',
  high: 'bg-destructive/12 text-destructive',
  medium: 'bg-warning/18 text-[oklch(0.45_0.12_70)]',
  low: 'bg-muted text-muted-foreground',
}

export function SeverityBadge({ severity, className }: { severity: Severity; className?: string }) {
  return (
    <span className={cn('rounded-full px-2 py-0.5 text-[11px] font-semibold whitespace-nowrap', STYLES[severity], className)}>
      {SEVERITY_LABELS[severity]}
    </span>
  )
}
