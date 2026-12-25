import {
  Building2,
  ClipboardList,
  FileSignature,
  FileText,
  Hammer,
  Home,
  Inbox,
  ScanSearch,
  Send,
  type LucideIcon,
} from 'lucide-react'

import { ArrowRight } from 'lucide-react'
import { Link } from 'react-router-dom'

import { CompanyDashboard } from '@/components/dashboard/CompanyDashboard'
import { StatTile } from '@/components/dashboard/StatTile'
import { AppShell } from '@/components/layout/AppShell'
import { PropertyCard } from '@/components/properties/PropertyCard'
import { QuoteRequestList } from '@/components/quotes/QuoteRequestList'
import { Button } from '@/components/ui/button'
import { useAuth } from '@/lib/auth'
import { formatDate } from '@/lib/format'
import { useDashboardStats, useProperties, useQuoteRequests, useReports } from '@/lib/queries'
import { INSPECTION_TYPE_LABELS, type DashboardStats, type ReportListItem, type Role } from '@/lib/types'
import { cn } from '@/lib/utils'

interface Stat {
  field: keyof DashboardStats
  label: string
  icon: LucideIcon
  hint?: string
}

/** Counts come from /dashboard/stats. */
const STATS: Record<Role, Stat[]> = {
  manager: [
    { field: 'properties', label: 'Properties', icon: Building2, hint: 'Under management' },
    { field: 'open_inspections', label: 'Open inspections', icon: ClipboardList },
    { field: 'findings_to_review', label: 'Findings to review', icon: ScanSearch },
    { field: 'quotes_waiting', label: 'Quotes waiting', icon: Hammer },
  ],
  landlord: [
    { field: 'properties', label: 'My properties', icon: Home, hint: 'Linked to your account' },
    { field: 'reports_to_sign', label: 'Reports to sign', icon: FileSignature },
    { field: 'quotes_waiting', label: 'Quotes to review', icon: Hammer },
  ],
  cto: [], // the CTO has the company dashboard instead
  trade: [
    { field: 'quote_requests', label: 'New requests', icon: Inbox, hint: 'Waiting for your quote' },
    { field: 'quotes_sent', label: 'Quotes sent', icon: Send },
  ],
}

function ReportRow({ r, role }: { r: ReportListItem; role: Role }) {
  const toSign = role === 'landlord' && !r.signed_by_me
  const note =
    role === 'landlord'
      ? r.signed_by_me
        ? 'Signed'
        : 'To sign'
      : r.signatures
        ? `${r.signatures} signature${r.signatures === 1 ? '' : 's'}`
        : 'Not signed yet'
  return (
    <li>
      <Link
        to={`/reports/${r.id}`}
        className="flex items-center gap-3 rounded-2xl border bg-card p-4 transition-colors outline-none hover:border-brand/50 focus-visible:ring-3 focus-visible:ring-ring/40"
      >
        <span className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-ink text-brand">
          <FileText className="size-5" />
        </span>
        <span className="min-w-0 flex-1">
          <span className="block truncate font-medium">{r.property_name}</span>
          <span className="block text-xs text-muted-foreground">
            {INSPECTION_TYPE_LABELS[r.inspection_type]} report · {formatDate(r.created_at)}
          </span>
        </span>
        <span
          className={cn(
            'shrink-0 rounded-full px-2 py-0.5 text-[11px] font-semibold',
            toSign ? 'bg-brand text-brand-foreground' : 'bg-muted text-muted-foreground',
          )}
        >
          {note}
        </span>
      </Link>
    </li>
  )
}

function greeting() {
  const h = new Date().getHours()
  return h < 12 ? 'Good morning' : h < 18 ? 'Good afternoon' : 'Good evening'
}

export function DashboardPage() {
  const { user } = useAuth()
  const isCto = user?.role === 'cto'
  const { data: counts } = useDashboardStats(!isCto)
  const seesProperties = user?.role === 'manager' || user?.role === 'landlord'
  const { data: properties = [] } = useProperties(seesProperties)
  const { data: reports = [] } = useReports(seesProperties)
  const { data: quotes = [] } = useQuoteRequests(!isCto)
  if (!user) return null
  if (isCto) return <CompanyDashboard name={user.name} />

  const stats = STATS[user.role]

  return (
    <AppShell>
      <section>
        <p className="text-sm font-medium text-brand-strong">{greeting()}</p>
        <h1 className="mt-1 text-3xl font-bold sm:text-4xl">{user.name.split(' ')[0]}, here's your overview</h1>
      </section>

      <section className={`mt-8 grid grid-cols-2 gap-3 sm:gap-4 ${stats.length === 3 ? 'lg:grid-cols-3' : stats.length > 3 ? 'lg:grid-cols-4' : ''}`}>
        {stats.map((s, i) => (
          <StatTile key={s.field} label={s.label} icon={s.icon} hint={s.hint} value={counts ? counts[s.field] : '–'} tone={i === 0 ? 'dark' : 'light'} />
        ))}
      </section>

      {(quotes.length > 0 || user.role === 'trade') && (
        <section className="mt-10">
          <div className="mb-4 flex items-end justify-between gap-3">
            <div>
              <h2 className="text-lg font-semibold">{user.role === 'trade' ? 'Jobs to quote' : 'Trade quotes'}</h2>
              <p className="text-sm text-muted-foreground">
                {user.role === 'trade'
                  ? 'Repairs property managers asked you to price.'
                  : 'Repairs out for quotes, and the ones agreed.'}
              </p>
            </div>
            {quotes.length > 4 && (
              <Button variant="ghost" asChild>
                <Link to="/quotes">
                  View all
                  <ArrowRight />
                </Link>
              </Button>
            )}
          </div>
          {quotes.length ? (
            <QuoteRequestList items={quotes.slice(0, 4)} isTrade={user.role === 'trade'} />
          ) : (
            <p className="rounded-2xl border bg-card p-5 text-sm text-muted-foreground">
              No jobs yet. Property managers will send you requests here.
            </p>
          )}
        </section>
      )}

      {seesProperties && reports.length > 0 && (
        <section className="mt-10">
          <h2 className="text-lg font-semibold">Reports</h2>
          <p className="text-sm text-muted-foreground">
            {user.role === 'landlord' ? 'Read and acknowledge your inspection reports.' : 'Latest reports and their signatures.'}
          </p>
          <ul className="mt-4 grid gap-3 md:grid-cols-2">
            {reports.slice(0, 4).map((r) => (
              <ReportRow key={r.id} r={r} role={user.role} />
            ))}
          </ul>
        </section>
      )}

      {seesProperties && properties.length > 0 && (
        <section className="mt-10">
          <div className="mb-4 flex items-end justify-between gap-3">
            <div>
              <h2 className="text-lg font-semibold">Recent properties</h2>
              <p className="text-sm text-muted-foreground">Jump back into a property.</p>
            </div>
            <Button variant="ghost" asChild>
              <Link to="/properties">
                View all
                <ArrowRight />
              </Link>
            </Button>
          </div>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {properties.slice(0, 3).map((p) => (
              <PropertyCard key={p.id} property={p} />
            ))}
          </div>
        </section>
      )}


    </AppShell>
  )
}
