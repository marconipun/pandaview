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
  Upload,
  type LucideIcon,
} from 'lucide-react'

import { ArrowRight } from 'lucide-react'
import { Link } from 'react-router-dom'

import { PlannedFeatureCard } from '@/components/dashboard/PlannedFeatureCard'
import { StatTile } from '@/components/dashboard/StatTile'
import { AppShell } from '@/components/layout/AppShell'
import { PropertyCard } from '@/components/properties/PropertyCard'
import { Button } from '@/components/ui/button'
import { useAuth } from '@/lib/auth'
import { useDashboardStats, useProperties } from '@/lib/queries'
import type { DashboardStats, Role } from '@/lib/types'

interface Feature {
  title: string
  description: string
  milestone: string
  icon: LucideIcon
}

interface Stat {
  field: keyof DashboardStats
  label: string
  icon: LucideIcon
  hint?: string
}

/** Counts come from /dashboard/stats; ones for later milestones stay 0 until then. */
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
  ],
  trade: [
    { field: 'quote_requests', label: 'New requests', icon: Inbox, hint: 'Waiting for your quote' },
    { field: 'quotes_sent', label: 'Quotes sent', icon: Send },
  ],
}

const FEATURES: Record<Role, Feature[]> = {
  manager: [
    { title: 'Upload evidence', description: 'Walkthrough videos and room photos.', milestone: 'M3', icon: Upload },
    { title: 'Review findings', description: 'Approve AI-drafted findings before sharing.', milestone: 'M6', icon: ScanSearch },
    { title: 'Reports', description: 'Print, share and track signatures.', milestone: 'M7', icon: FileText },
    { title: 'Trade quotes', description: 'Request, compare and accept quotes.', milestone: 'M8', icon: Hammer },
  ],
  landlord: [
    { title: 'Reports to sign', description: 'Read and acknowledge inspection reports.', milestone: 'M7', icon: FileSignature },
  ],
  trade: [
    { title: 'Quote requests', description: 'Jobs you have been invited to quote for.', milestone: 'M8', icon: Inbox },
    { title: 'My quotes', description: 'Submit and update your quotes.', milestone: 'M8', icon: Send },
  ],
}

function greeting() {
  const h = new Date().getHours()
  return h < 12 ? 'Good morning' : h < 18 ? 'Good afternoon' : 'Good evening'
}

export function DashboardPage() {
  const { user } = useAuth()
  const { data: counts } = useDashboardStats()
  const seesProperties = user?.role === 'manager' || user?.role === 'landlord'
  const { data: properties = [] } = useProperties(seesProperties)
  if (!user) return null

  const stats = STATS[user.role]

  return (
    <AppShell>
      <section>
        <p className="text-sm font-medium text-brand">{greeting()}</p>
        <h1 className="mt-1 text-3xl font-bold sm:text-4xl">{user.name.split(' ')[0]}, here's your overview</h1>
      </section>

      <section className={`mt-8 grid grid-cols-2 gap-3 sm:gap-4 ${stats.length > 2 ? 'lg:grid-cols-4' : ''}`}>
        {stats.map((s, i) => (
          <StatTile key={s.field} label={s.label} icon={s.icon} hint={s.hint} value={counts ? counts[s.field] : '–'} tone={i === 0 ? 'dark' : 'light'} />
        ))}
      </section>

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

      <section className="mt-10">
        <h2 className="text-lg font-semibold">Coming next</h2>
        <p className="text-sm text-muted-foreground">These tools are on the way.</p>
        <div className="mt-4 grid gap-4 md:grid-cols-2">
          {FEATURES[user.role].map((f) => (
            <PlannedFeatureCard key={f.title} {...f} />
          ))}
        </div>
      </section>
    </AppShell>
  )
}
