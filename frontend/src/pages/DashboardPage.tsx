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

import { PlannedFeatureCard } from '@/components/dashboard/PlannedFeatureCard'
import { StatTile } from '@/components/dashboard/StatTile'
import { AppShell } from '@/components/layout/AppShell'
import { useAuth } from '@/lib/auth'
import type { Role } from '@/lib/types'

interface Feature {
  title: string
  description: string
  milestone: string
  icon: LucideIcon
}

interface Stat {
  label: string
  icon: LucideIcon
  hint?: string
}

/** Stats show 0 until the features behind them exist. */
const STATS: Record<Role, Stat[]> = {
  manager: [
    { label: 'Properties', icon: Building2, hint: 'Under management' },
    { label: 'Open inspections', icon: ClipboardList },
    { label: 'Findings to review', icon: ScanSearch },
    { label: 'Quotes waiting', icon: Hammer },
  ],
  landlord: [
    { label: 'My properties', icon: Home, hint: 'Linked to your account' },
    { label: 'Reports to sign', icon: FileSignature },
  ],
  trade: [
    { label: 'New requests', icon: Inbox, hint: 'Waiting for your quote' },
    { label: 'Quotes sent', icon: Send },
  ],
}

const FEATURES: Record<Role, Feature[]> = {
  manager: [
    { title: 'Properties & rooms', description: 'Add properties and their rooms.', milestone: 'M2', icon: Building2 },
    { title: 'Inspections', description: 'Check-in, check-out, mid-term or general.', milestone: 'M2', icon: ClipboardList },
    { title: 'Upload evidence', description: 'Walkthrough videos and room photos.', milestone: 'M3', icon: Upload },
    { title: 'Review findings', description: 'Approve AI-drafted findings before sharing.', milestone: 'M6', icon: ScanSearch },
    { title: 'Reports', description: 'Print, share and track signatures.', milestone: 'M7', icon: FileText },
    { title: 'Trade quotes', description: 'Request, compare and accept quotes.', milestone: 'M8', icon: Hammer },
  ],
  landlord: [
    { title: 'My properties', description: 'Properties you are linked to.', milestone: 'M2', icon: Home },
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
          <StatTile key={s.label} {...s} value={0} tone={i === 0 ? 'dark' : 'light'} />
        ))}
      </section>

      <section className="mt-10">
        <h2 className="text-lg font-semibold">Your workspace</h2>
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
