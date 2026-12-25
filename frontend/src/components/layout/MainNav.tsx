import { Building2, Hammer, LayoutDashboard, ShieldCheck, Users } from 'lucide-react'
import { NavLink, useLocation } from 'react-router-dom'

import { useAuth } from '@/lib/auth'
import type { Role } from '@/lib/types'
import { cn } from '@/lib/utils'

interface NavItem {
  to: string
  label: string
  icon: typeof LayoutDashboard
  roles: Role[]
  /** Other paths that count as this section (inspection pages belong to Properties). */
  also?: string[]
}

const LINKS: NavItem[] = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard, roles: ['manager', 'landlord', 'trade', 'cto'] },
  { to: '/properties', label: 'Properties', icon: Building2, roles: ['manager', 'landlord', 'cto'], also: ['/inspections'] },
  { to: '/quotes', label: 'Quotes', icon: Hammer, roles: ['manager', 'landlord', 'trade', 'cto'] },
  { to: '/people', label: 'People', icon: Users, roles: ['manager'] },
  { to: '/accounts', label: 'Accounts', icon: ShieldCheck, roles: ['cto'] },
]

export function MainNav() {
  const { user } = useAuth()
  const { pathname } = useLocation()
  if (!user) return null

  return (
    <nav className="flex items-center gap-1" aria-label="Main">
      {LINKS.filter((l) => l.roles.includes(user.role)).map(({ to, label, icon: Icon, also = [] }) => (
        <NavLink
          key={to}
          to={to}
          end={to === '/'}
          className={({ isActive }) =>
            cn(
              'inline-flex h-10 min-w-11 items-center justify-center gap-2 rounded-full px-3 text-sm sm:h-auto sm:py-1.5 font-medium transition-colors outline-none focus-visible:ring-2 focus-visible:ring-brand',
              isActive || also.some((p) => pathname.startsWith(p))
                ? 'bg-white/10 text-white'
                : 'text-white/60 hover:text-white',
            )
          }
        >
          <Icon className="size-4" />
          <span className="hidden sm:inline">{label}</span>
        </NavLink>
      ))}
    </nav>
  )
}
