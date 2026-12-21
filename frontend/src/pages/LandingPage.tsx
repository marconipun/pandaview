import { ArrowRight, ArrowUpRight, Check, ChevronDown } from 'lucide-react'
import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'

import { Logo } from '@/components/brand/Logo'
import { NAV, PILOT, QUESTIONS, ROLES, STEPS } from '@/components/marketing/content'
import { SampleInspection } from '@/components/marketing/SampleInspection'
import { Button } from '@/components/ui/button'

const YEAR = new Date().getFullYear()

/** Public marketing page. Visitors see it at "/"; signed-in users get their dashboard there instead. */
export function LandingPage() {
  return (
    <div className="min-h-svh bg-background">
      <header className="sticky top-0 z-20 bg-ink">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between gap-4 px-4 sm:px-6">
          <Logo tone="light" />
          <nav className="hidden gap-6 md:flex" aria-label="Main">
            {NAV.map((n) => (
              <a key={n.href} href={n.href} className="rounded text-sm text-white/70 outline-none hover:text-white focus-visible:ring-2 focus-visible:ring-brand">
                {n.label}
              </a>
            ))}
          </nav>
          <Button asChild className="h-9 px-4">
            <Link to="/login">Log in</Link>
          </Button>
        </div>
      </header>

      <main>
        <section className="bg-ink text-ink-foreground">
          <div className="mx-auto grid max-w-6xl items-center gap-10 px-4 pt-10 pb-16 sm:px-6 lg:grid-cols-[1fr_1.05fr] lg:gap-14 lg:pt-16 lg:pb-24">
            <div>
              <h1 className="text-4xl leading-[1.08] font-bold text-balance text-white sm:text-5xl">
                Film the property. Get the inspection written up.
              </h1>
              <p className="mt-5 max-w-md text-lg text-white/70">
                PandaView sorts your walkthrough video and photos by room and drafts the issues it finds. You check them
                before anyone else sees them.
              </p>
              <div className="mt-8 flex flex-wrap gap-3">
                <DemoButton />
                <Button asChild variant="ghost" className="h-11 px-5 text-base text-white hover:bg-white/10 hover:text-white">
                  <a href="#how">How it works</a>
                </Button>
              </div>
            </div>
            <SampleInspection />
          </div>
        </section>

        <Section id="how" title="From walkthrough to report">
          <ol className="grid gap-x-8 gap-y-10 sm:grid-cols-2 lg:grid-cols-4">
            {STEPS.map((s, i) => (
              <li key={s.title} className="border-t-2 border-ink pt-4">
                <span className="font-heading text-3xl font-bold text-brand-strong">{i + 1}</span>
                <h3 className="mt-3 text-lg font-semibold">{s.title}</h3>
                <p className="mt-1.5 text-muted-foreground">{s.text}</p>
                {s.soon && <Soon className="mt-3 block" />}
              </li>
            ))}
          </ol>
        </Section>

        <div className="border-y bg-card">
          <Section id="roles" title="Everyone sees only their part">
            <div className="grid gap-10 md:grid-cols-3 md:gap-0 md:divide-x">
              {ROLES.map((r) => (
                <div key={r.title} className="md:px-8 md:first:pl-0 md:last:pr-0">
                  <h3 className="text-xl font-semibold">{r.title}</h3>
                  {r.soon && <Soon className="mt-2 block" />}
                  <p className="mt-2 text-muted-foreground">{r.text}</p>
                  <ul className="mt-5 space-y-2.5 text-sm">
                    {r.points.map((p, i) => (
                      <li key={p} className="flex gap-2.5">
                        <Check className="mt-0.5 size-4 shrink-0 text-brand-strong" />
                        <span>
                          {p}
                          {r.soonPoint === i && <Soon className="mt-1 block" />}
                        </span>
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          </Section>
        </div>

        <section id="pilot" className="scroll-mt-16 bg-brand text-brand-foreground">
          <div className="mx-auto grid max-w-6xl gap-10 px-4 py-16 sm:px-6 lg:grid-cols-[1.3fr_1fr] lg:gap-20 lg:py-20">
            <div>
              <h2 className="text-3xl font-bold sm:text-4xl">{PILOT.title}</h2>
              <p className="mt-4 max-w-xl text-lg">{PILOT.text}</p>
              <div className="mt-8 flex flex-wrap items-center gap-x-5 gap-y-3">
                <Button asChild className="h-11 bg-ink px-5 text-base text-white hover:bg-ink/85">
                  <a href={PILOT.url} target="_blank" rel="noreferrer">
                    Tell us about your work
                    <ArrowUpRight />
                  </a>
                </Button>
                <span className="text-sm">{PILOT.partners}</span>
              </div>
            </div>
            <div>
              <h3 className="font-semibold">{PILOT.topicsTitle}</h3>
              <ul className="mt-3 divide-y divide-ink/20 border-y border-ink/20">
                {PILOT.topics.map((t) => (
                  <li key={t} className="py-3.5">
                    {t}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </section>

        <Section id="questions" title="Questions">
          <div className="max-w-3xl divide-y border-y">
            {QUESTIONS.map((item) => (
              <details key={item.q} className="group">
                <summary className="flex cursor-pointer list-none items-center justify-between gap-4 rounded py-5 font-medium outline-none focus-visible:ring-3 focus-visible:ring-ring/50 [&::-webkit-details-marker]:hidden">
                  {item.q}
                  <ChevronDown className="size-5 shrink-0 text-muted-foreground transition-transform group-open:rotate-180" />
                </summary>
                <p className="max-w-2xl pb-5 text-muted-foreground">{item.a}</p>
              </details>
            ))}
          </div>
        </Section>

        <section className="bg-ink text-ink-foreground">
          <div className="mx-auto flex max-w-6xl flex-col items-start justify-between gap-6 px-4 py-14 sm:px-6 md:flex-row md:items-center">
            <div>
              <h2 className="text-3xl font-bold text-white">Try it with a sample property</h2>
              <p className="mt-2 text-white/70">Sign in as a manager, landlord or tradesperson. No account needed.</p>
            </div>
            <DemoButton />
          </div>
        </section>
      </main>

      <footer className="bg-ink">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 border-t border-white/10 px-4 py-6 text-sm text-white/60 sm:px-6">
          <span>© {YEAR} PandaView</span>
          <span>Photos: Unsplash contributors, CC0</span>
        </div>
      </footer>
    </div>
  )
}

function Section({ id, title, children }: { id: string; title: string; children: ReactNode }) {
  return (
    <section id={id} className="mx-auto max-w-6xl scroll-mt-16 px-4 py-16 sm:px-6 lg:py-24">
      <h2 className="mb-10 text-3xl font-bold sm:text-4xl">{title}</h2>
      {children}
    </section>
  )
}

function DemoButton() {
  return (
    <Button asChild className="h-11 px-5 text-base">
      <Link to="/login">
        Try the demo
        <ArrowRight />
      </Link>
    </Button>
  )
}

/** Marks features that are planned but not built yet. */
function Soon({ className = '' }: { className?: string }) {
  return (
    <span className={`w-fit rounded-md bg-brand-soft px-2 py-0.5 text-xs font-medium whitespace-nowrap text-accent-foreground ${className}`}>
      Coming soon
    </span>
  )
}
