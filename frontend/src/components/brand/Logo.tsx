import { cn } from '@/lib/utils'

/** Panda-in-a-house mark. Black tile, green roof, white panda face. */
export function LogoMark({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 40 40" aria-hidden="true" className={cn('size-9 shrink-0', className)}>
      <rect width="40" height="40" rx="10" className="fill-ink" />
      {/* roof */}
      <path d="M8 19 20 9l12 10" fill="none" strokeWidth="3.2" strokeLinecap="round" strokeLinejoin="round" className="stroke-brand" />
      {/* ears */}
      <circle cx="13.6" cy="20" r="2.6" className="fill-white" />
      <circle cx="26.4" cy="20" r="2.6" className="fill-white" />
      {/* face */}
      <ellipse cx="20" cy="25.5" rx="8.2" ry="7" className="fill-white" />
      {/* eye patches */}
      <ellipse cx="16.8" cy="24.6" rx="2" ry="2.5" transform="rotate(-25 16.8 24.6)" className="fill-ink" />
      <ellipse cx="23.2" cy="24.6" rx="2" ry="2.5" transform="rotate(25 23.2 24.6)" className="fill-ink" />
      <circle cx="20" cy="28.6" r="1.1" className="fill-ink" />
    </svg>
  )
}

interface LogoProps {
  className?: string
  /** Use "light" on dark backgrounds. */
  tone?: 'dark' | 'light'
}

export function Logo({ className, tone = 'dark' }: LogoProps) {
  return (
    <span className={cn('inline-flex items-center gap-2.5', className)}>
      <LogoMark className={tone === 'light' ? 'ring-1 ring-white/15 rounded-[10px]' : undefined} />
      <span className={cn('font-heading text-xl font-bold tracking-tight', tone === 'light' ? 'text-white' : 'text-ink')}>
        Panda<span className="text-brand">View</span>
      </span>
    </span>
  )
}
