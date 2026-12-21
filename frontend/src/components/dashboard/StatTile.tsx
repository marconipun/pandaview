import type { LucideIcon } from 'lucide-react'

import { cn } from '@/lib/utils'

interface StatTileProps {
  label: string
  value: number | string
  icon: LucideIcon
  /** "dark" = navy tile for the headline number. */
  tone?: 'light' | 'dark'
  hint?: string
}

export function StatTile({ label, value, icon: Icon, tone = 'light', hint }: StatTileProps) {
  const dark = tone === 'dark'
  return (
    <div
      className={cn(
        'relative overflow-hidden rounded-2xl p-4 sm:p-5',
        dark ? 'bg-ink text-ink-foreground' : 'border bg-card shadow-xs',
      )}
    >
      {dark && <div className="pointer-events-none absolute -top-10 -right-10 size-32 rounded-full bg-brand/30 blur-2xl" />}
      <div className="relative flex items-start justify-between gap-3">
        <span className={cn('text-xs sm:text-sm', dark ? 'text-white/60' : 'text-muted-foreground')}>{label}</span>
        <span
          className={cn(
            'flex size-8 shrink-0 items-center justify-center rounded-xl sm:size-9',
            dark ? 'bg-brand text-brand-foreground' : 'bg-brand-soft text-brand-strong',
          )}
        >
          <Icon className="size-4" />
        </span>
      </div>
      <p className={cn('relative mt-2 font-heading text-2xl font-bold sm:mt-3 sm:text-3xl', dark && 'text-white')}>{value}</p>
      {hint && <p className={cn('relative mt-1 text-xs', dark ? 'text-white/50' : 'text-muted-foreground')}>{hint}</p>}
    </div>
  )
}
