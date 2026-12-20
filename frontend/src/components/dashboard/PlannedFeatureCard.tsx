import type { LucideIcon } from 'lucide-react'

interface PlannedFeatureCardProps {
  title: string
  description: string
  milestone: string
  icon: LucideIcon
}

/** Placeholder for a feature that arrives in a later milestone. */
export function PlannedFeatureCard({ title, description, milestone, icon: Icon }: PlannedFeatureCardProps) {
  return (
    <div className="group flex gap-4 rounded-2xl border bg-card p-5 shadow-xs transition-all hover:-translate-y-0.5 hover:border-brand/40 hover:shadow-md">
      <span className="flex size-11 shrink-0 items-center justify-center rounded-xl bg-ink text-brand transition-colors group-hover:bg-brand group-hover:text-brand-foreground">
        <Icon className="size-5" />
      </span>
      <div className="min-w-0 flex-1">
        <div className="flex items-start justify-between gap-2">
          <h3 className="font-semibold">{title}</h3>
          <span className="shrink-0 rounded-full bg-muted px-2 py-0.5 text-[11px] font-medium text-muted-foreground">
            Coming in {milestone}
          </span>
        </div>
        <p className="mt-1 text-sm text-muted-foreground">{description}</p>
      </div>
    </div>
  )
}
