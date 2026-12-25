import { Briefcase, ChevronRight, KeyRound, ShieldCheck, Wrench, type LucideIcon } from 'lucide-react'
import { useEffect, useState } from 'react'

import { api } from '@/lib/api'
import { ROLE_LABELS, type DemoAccount, type Role } from '@/lib/types'

export const DEMO_PASSWORD = 'demo1234'

const ROLE_ICONS: Record<Role, LucideIcon> = {
  manager: Briefcase,
  landlord: KeyRound,
  trade: Wrench,
  cto: ShieldCheck,
}

interface DemoAccountButtonsProps {
  onPick: (account: DemoAccount) => void
  /** Email of the account currently filled in, to highlight it. */
  selectedEmail?: string
}

/** One card per demo login, loaded from the API (hidden when the API returns none). */
export function DemoAccountButtons({ onPick, selectedEmail }: DemoAccountButtonsProps) {
  const [accounts, setAccounts] = useState<DemoAccount[]>([])

  useEffect(() => {
    api<DemoAccount[]>('/auth/demo-accounts')
      .then(setAccounts)
      .catch(() => setAccounts([]))
  }, [])

  if (accounts.length === 0) return null

  return (
    <div className="flex flex-col gap-3">
      <div className="flex items-center gap-3 text-xs text-muted-foreground">
        <span className="h-px flex-1 bg-border" />
        Try a demo account
        <span className="h-px flex-1 bg-border" />
      </div>
      <div className="grid gap-2 sm:grid-cols-2">
        {accounts.map((a) => {
          const Icon = ROLE_ICONS[a.role]
          const selected = a.email === selectedEmail
          return (
            <button
              key={a.email}
              type="button"
              onClick={() => onPick(a)}
              aria-pressed={selected}
              className="group flex items-center gap-3 rounded-xl border bg-card p-3 text-left transition-all outline-none hover:border-brand/50 hover:shadow-sm focus-visible:ring-3 focus-visible:ring-ring/40 aria-pressed:border-brand aria-pressed:bg-brand-soft"
            >
              <span className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-ink text-brand">
                <Icon className="size-4" />
              </span>
              <span className="min-w-0 flex-1">
                <span className="block truncate text-sm font-medium">{a.name}</span>
                <span className="block truncate text-xs text-muted-foreground">{ROLE_LABELS[a.role]}</span>
              </span>
              <ChevronRight className="size-4 text-muted-foreground transition-transform group-hover:translate-x-0.5" />
            </button>
          )
        })}
      </div>
      <p className="text-center text-xs text-muted-foreground">
        Password for all demo accounts: <code className="rounded bg-muted px-1.5 py-0.5 font-mono">{DEMO_PASSWORD}</code>
      </p>
    </div>
  )
}
