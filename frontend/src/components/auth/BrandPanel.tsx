import { Camera, ClipboardCheck, FileSignature } from 'lucide-react'
import { Link } from 'react-router-dom'

import { Logo } from '@/components/brand/Logo'

const YEAR = new Date().getFullYear()

const STEPS = [
  { icon: Camera, title: 'Film or photograph', text: 'Walk the property once. Upload from your phone.' },
  { icon: ClipboardCheck, title: 'Review AI findings', text: 'Evidence is sorted by room. You approve every finding.' },
  { icon: FileSignature, title: 'Share and get quotes', text: 'Signable reports and trade quotes in one place.' },
]

/** Black brand panel shown beside the login form on larger screens. */
export function BrandPanel() {
  return (
    <aside className="relative hidden overflow-hidden bg-ink p-10 text-ink-foreground lg:flex lg:flex-col lg:justify-between">
      {/* soft green glow */}
      <div className="pointer-events-none absolute -top-32 -right-32 size-96 rounded-full bg-brand/30 blur-3xl" />
      <div className="pointer-events-none absolute -bottom-40 -left-24 size-96 rounded-full bg-brand/15 blur-3xl" />

      <Link to="/" aria-label="PandaView home" className="relative w-fit rounded-lg outline-none focus-visible:ring-2 focus-visible:ring-brand">
        <Logo tone="light" />
      </Link>

      <div className="relative max-w-md">
        <h2 className="text-4xl leading-tight font-bold text-white">
          Property inspections, <span className="text-brand">done in minutes.</span>
        </h2>
        <ul className="mt-10 flex flex-col gap-6">
          {STEPS.map(({ icon: Icon, title, text }) => (
            <li key={title} className="flex gap-4">
              <span className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-white/5 ring-1 ring-white/10">
                <Icon className="size-5 text-brand" />
              </span>
              <span>
                <span className="block font-semibold text-white">{title}</span>
                <span className="block text-sm text-white/60">{text}</span>
              </span>
            </li>
          ))}
        </ul>
      </div>

      <p className="relative text-xs text-white/40">© {YEAR} PandaView</p>
    </aside>
  )
}
