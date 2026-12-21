import { cn } from '@/lib/utils'

/**
 * The PandaView mark, redrawn from the logo artwork: a white double "P" with a lime ear and eye on navy.
 * With tile={false} it is cropped close, for navy backgrounds. public/favicon.svg is the same drawing; change both together.
 */
export function LogoMark({ className, tile = true }: { className?: string; tile?: boolean }) {
  return (
    <svg viewBox={tile ? '0 0 1280 1280' : '134 131 1020 1020'} aria-hidden="true" className={cn('size-9 shrink-0', className)}>
      {tile && <rect width="1280" height="1280" rx="280" className="fill-ink" />}
      {/* ear, tucked behind the bowl of the P */}
      <path d="M814 324A110.5 110.5 0 1 1 958 425" fill="none" strokeWidth="65" className="stroke-brand" />
      <path
        d="M224 1106V262H718A346 351.5 0 0 1 718 965A346 351.5 0 0 1 508 891V1106H415V619H508V742A255 261.5 0 0 0 718 881A255 261.5 0 0 0 718 358H327V1106Z"
        className="fill-white"
      />
      {/* eye */}
      <path d="M579 763Q718 647 859 763Q718 881 579 763Z" className="fill-brand" />
      <path d="M665 738Q718 729 772 738A54 51 0 0 1 665 738Z" className="fill-ink" opacity="0.6" />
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
      <LogoMark tile={tone === 'dark'} />
      <span className={cn('font-heading text-xl font-bold tracking-tight', tone === 'light' ? 'text-white' : 'text-ink')}>
        Panda<span className={tone === 'light' ? 'text-brand' : 'text-brand-strong'}>View</span>
      </span>
    </span>
  )
}
