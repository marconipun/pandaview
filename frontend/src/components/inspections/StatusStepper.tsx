import { Check } from 'lucide-react'

import { cn } from '@/lib/utils'
import { INSPECTION_STATUS_LABELS, type InspectionStatus } from '@/lib/types'

const STEPS: InspectionStatus[] = ['draft', 'in_progress', 'in_review', 'completed']

/** Shows where an inspection is in its workflow. */
export function StatusStepper({ status }: { status: InspectionStatus }) {
  const current = STEPS.indexOf(status)
  return (
    <ol className="flex items-center gap-2" aria-label="Inspection progress">
      {STEPS.map((step, i) => {
        const done = i < current || status === 'completed'
        const active = i === current && status !== 'completed'
        return (
          <li key={step} className="flex flex-1 items-center gap-2" aria-current={active ? 'step' : undefined}>
            <span
              className={cn(
                'flex size-7 shrink-0 items-center justify-center rounded-full text-xs font-semibold',
                done && 'bg-brand text-brand-foreground',
                active && 'bg-ink text-white ring-4 ring-brand/25',
                !done && !active && 'bg-muted text-muted-foreground',
              )}
            >
              {done ? <Check className="size-4" /> : i + 1}
            </span>
            <span className={cn('hidden text-sm sm:block', active ? 'font-medium' : 'text-muted-foreground')}>
              {INSPECTION_STATUS_LABELS[step]}
            </span>
            {i < STEPS.length - 1 && <span className={cn('h-0.5 flex-1 rounded', done ? 'bg-brand' : 'bg-border')} />}
          </li>
        )
      })}
    </ol>
  )
}
