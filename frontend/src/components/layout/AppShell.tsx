import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'

import { Logo } from '@/components/brand/Logo'
import { MainNav } from '@/components/layout/MainNav'
import { UserMenu } from '@/components/layout/UserMenu'

/** Page frame for signed-in users: navy top bar with logo, navigation and user menu. */
export function AppShell({ children }: { children: ReactNode }) {
  return (
    <div className="min-h-svh bg-background">
      <header className="sticky top-0 z-20 bg-ink print:hidden">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between gap-3 px-4 sm:px-6">
          <div className="flex min-w-0 items-center gap-2 sm:gap-6">
            <Link to="/" aria-label="PandaView home" className="shrink-0 rounded-lg outline-none focus-visible:ring-2 focus-visible:ring-brand">
              <Logo tone="light" className="[&>span:last-child]:hidden sm:[&>span:last-child]:inline" />
            </Link>
            <MainNav />
          </div>
          <UserMenu />
        </div>
        {/* thin lime accent line */}
        <div className="h-0.5 bg-gradient-to-r from-brand via-brand/60 to-transparent" />
      </header>
      <main className="mx-auto max-w-6xl px-4 py-8 sm:px-6 print:max-w-none print:p-0">{children}</main>
    </div>
  )
}
