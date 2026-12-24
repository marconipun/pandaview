import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { ChevronLeft } from 'lucide-react'

interface PageHeaderProps {
  title: ReactNode
  description?: ReactNode
  /** Small link above the title, e.g. back to the list. */
  back?: { to: string; label: string }
  eyebrow?: ReactNode
  actions?: ReactNode
}

export function PageHeader({ title, description, back, eyebrow, actions }: PageHeaderProps) {
  return (
    <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
      <div className="min-w-0">
        {back && (
          <Link
            to={back.to}
            className="mb-1 inline-flex min-h-10 items-center gap-1 text-sm sm:mb-3 sm:min-h-0 text-muted-foreground transition-colors hover:text-brand-strong"
          >
            <ChevronLeft className="size-4" />
            {back.label}
          </Link>
        )}
        {eyebrow && <div className="mb-1 text-sm font-medium text-brand-strong">{eyebrow}</div>}
        <h1 className="text-3xl font-bold break-words">{title}</h1>
        {description && <p className="mt-1 text-muted-foreground">{description}</p>}
      </div>
      {actions && <div className="flex shrink-0 flex-wrap gap-2">{actions}</div>}
    </div>
  )
}
