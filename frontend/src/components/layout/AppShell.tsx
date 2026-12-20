import type { ReactNode } from 'react'

import { Logo } from '@/components/brand/Logo'
import { UserMenu } from '@/components/layout/UserMenu'

/** Page frame for signed-in users: black top bar with logo and user menu. */
export function AppShell({ children }: { children: ReactNode }) {
  return (
    <div className="min-h-svh bg-background">
      <header className="sticky top-0 z-20 bg-ink">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between gap-3 px-4 sm:px-6">
          <Logo tone="light" />
          <UserMenu />
        </div>
        {/* thin green accent line */}
        <div className="h-0.5 bg-gradient-to-r from-brand via-brand/60 to-transparent" />
      </header>
      <main className="mx-auto max-w-6xl px-4 py-8 sm:px-6">{children}</main>
    </div>
  )
}
