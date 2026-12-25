import { Bot, Building2, ClipboardList, FileSignature, Hammer, PoundSterling, ScanSearch, ShieldCheck, Users } from 'lucide-react'
import { Link } from 'react-router-dom'

import { ErrorState } from '@/components/common/ErrorState'
import { StatTile } from '@/components/dashboard/StatTile'
import { AppShell } from '@/components/layout/AppShell'
import { Skeleton } from '@/components/ui/skeleton'
import { formatMoney } from '@/lib/format'
import { useInsights } from '@/lib/queries'
import {
  FINDING_STATUS_LABELS,
  INSPECTION_STATUS_LABELS,
  SEVERITY_LABELS,
  type CompanyInsights,
  type CountRow,
  type FindingStatus,
  type InspectionStatus,
  type Severity,
} from '@/lib/types'

const AI_LABELS: Record<string, string> = {
  gemini: 'Gemini',
  'gemini+mock': 'Gemini, demo AI for some',
  mock: 'Demo AI',
}
const ROLE_PLURAL = { manager: 'Managers', landlord: 'Landlords', trade: 'Tradespeople' }

function Card({ title, hint, children }: { title: string; hint?: string; children: React.ReactNode }) {
  return (
    <section className="rounded-2xl border bg-card p-4 sm:p-5">
      <h2 className="font-semibold">{title}</h2>
      {hint && <p className="text-xs text-muted-foreground">{hint}</p>}
      <div className="mt-4">{children}</div>
    </section>
  )
}

/** One series of counts as thin horizontal bars, each labelled with its value (no colour needed to read it). */
function Bars({ rows, label = (r) => r.label, empty = 'Nothing yet' }: {
  rows: CountRow[]
  label?: (r: CountRow) => string
  empty?: string
}) {
  const max = Math.max(1, ...rows.map((r) => r.count))
  if (!rows.some((r) => r.count)) return <p className="text-sm text-muted-foreground">{empty}</p>
  return (
    <ul className="grid gap-2.5">
      {rows.map((r) => (
        <li key={r.label} className="grid grid-cols-[minmax(0,9rem)_1fr_2.5rem] items-center gap-3 text-sm" title={`${label(r)}: ${r.count}`}>
          <span className="truncate text-muted-foreground">{label(r)}</span>
          <span className="h-2.5 rounded-full bg-muted">
            <span
              className="block h-full rounded-full bg-brand-strong"
              style={{ width: `${(r.count / max) * 100}%`, minWidth: r.count ? 6 : 0 }}
            />
          </span>
          <span className="text-right font-medium tabular-nums">{r.count}</span>
        </li>
      ))}
    </ul>
  )
}

/** Inspections started per month: one series, columns with the value on hover and in the table below. */
function Months({ data }: { data: CompanyInsights['months'] }) {
  const max = Math.max(1, ...data.map((m) => m.inspections))
  const name = (m: string) =>
    new Date(`${m}-01T00:00:00`).toLocaleDateString('en-GB', { month: 'short' })
  return (
    <div>
      <div className="flex h-32 items-end gap-2 border-b" role="img" aria-label="Inspections started per month">
        {data.map((m) => (
          <div key={m.month} className="group relative flex h-full flex-1 items-end justify-center" title={`${name(m.month)}: ${m.inspections} inspections, ${m.findings} findings`}>
            <span
              className="w-full max-w-10 rounded-t-[4px] bg-brand-strong transition-opacity group-hover:opacity-80"
              style={{ height: `${(m.inspections / max) * 100}%`, minHeight: m.inspections ? 4 : 0 }}
            />
          </div>
        ))}
      </div>
      <table className="mt-2 w-full table-fixed text-center text-xs">
        <tbody>
          <tr className="text-muted-foreground">
            {data.map((m) => (
              <td key={m.month}>{name(m.month)}</td>
            ))}
          </tr>
          <tr className="font-medium tabular-nums">
            {data.map((m) => (
              <td key={m.month}>{m.inspections}</td>
            ))}
          </tr>
        </tbody>
      </table>
    </div>
  )
}

/** The CTO's home: insights across the whole company (D-025). */
export function CompanyDashboard({ name }: { name: string }) {
  const { data, isPending, error, refetch } = useInsights()

  return (
    <AppShell>
      <section className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="text-sm font-medium text-brand-strong">Company overview</p>
          <h1 className="mt-1 text-3xl font-bold sm:text-4xl">{name.split(' ')[0]}, here's how PandaView is doing</h1>
        </div>
        <Link to="/accounts" className="inline-flex items-center gap-1.5 text-sm font-medium text-brand-strong hover:underline">
          <ShieldCheck className="size-4" />
          Manage accounts
        </Link>
      </section>
      {data?.demo && (
        <p className="mt-3 rounded-xl bg-brand-soft/60 px-3 py-2 text-xs text-muted-foreground">
          Demo CTO: you see the demo company only, and account changes are switched off.
        </p>
      )}

      {isPending ? (
        <Skeleton className="mt-8 h-64 rounded-2xl" />
      ) : error || !data ? (
        <div className="mt-8">
          <ErrorState error={error} onRetry={() => refetch()} />
        </div>
      ) : (
        <>
          <section className="mt-8 grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-4">
            <StatTile tone="dark" label="Properties" icon={Building2} value={data.properties} hint="Across all managers" />
            <StatTile
              label="Open inspections"
              icon={ClipboardList}
              value={data.inspections_by_status.filter((s) => s.label !== 'completed').reduce((n, s) => n + s.count, 0)}
            />
            <StatTile label="Reports signed" icon={FileSignature} value={`${data.reports_signed} / ${data.reports}`} />
            <StatTile label="Accepted work" icon={PoundSterling} value={formatMoney(data.accepted_value_pence)} />
          </section>

          <div className="mt-6 grid gap-4 lg:grid-cols-2">
            <Card title="Inspections started" hint="Last six months">
              <Months data={data.months} />
            </Card>
            <Card title="Inspections by stage">
              <Bars rows={data.inspections_by_status} label={(r) => INSPECTION_STATUS_LABELS[r.label as InspectionStatus]} />
            </Card>
            <Card title="Findings by severity" hint="Every finding, AI-drafted or added by a manager">
              <Bars rows={data.findings_by_severity} label={(r) => SEVERITY_LABELS[r.label as Severity]} />
            </Card>
            <Card title="Repairs" hint="Where findings are in the repair journey">
              <Bars rows={data.findings_by_status} label={(r) => FINDING_STATUS_LABELS[r.label as FindingStatus]} />
            </Card>
            <Card title="Most common issues">
              <Bars rows={data.top_issues} empty="No findings yet" />
            </Card>
            <Card title="Trade quotes">
              <dl className="grid grid-cols-2 gap-4 text-sm">
                {[
                  ['Requests open', data.quote_requests_open],
                  ['Requests accepted', data.quote_requests_accepted],
                  ['Average quote', data.average_quote_pence != null ? formatMoney(data.average_quote_pence) : '–'],
                  ['Days to accept', data.average_days_to_accept == null ? '–' : data.average_days_to_accept < 1 ? 'Under 1' : data.average_days_to_accept],
                ].map(([k, v]) => (
                  <div key={k}>
                    <dt className="text-muted-foreground">{k}</dt>
                    <dd className="text-xl font-semibold tabular-nums">{v}</dd>
                  </div>
                ))}
              </dl>
            </Card>
            <Card title="People" hint="Active, waiting to set a password, or suspended">
              <table className="w-full text-sm">
                <thead className="text-left text-xs text-muted-foreground">
                  <tr>
                    <th className="pb-2 font-normal"><Users className="inline size-3.5" /> Role</th>
                    <th className="pb-2 text-right font-normal">Active</th>
                    <th className="pb-2 text-right font-normal">Invited</th>
                    <th className="pb-2 text-right font-normal">Suspended</th>
                  </tr>
                </thead>
                <tbody className="tabular-nums">
                  {data.people.map((p) => (
                    <tr key={p.role} className="border-t">
                      <td className="py-2">{ROLE_PLURAL[p.role]}</td>
                      <td className="py-2 text-right font-medium">{p.active}</td>
                      <td className="py-2 text-right">{p.invited}</td>
                      <td className="py-2 text-right">{p.suspended}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Card>
            <Card title="AI analysis" hint="Which AI did the work, per finished analysis">
              <div className="mb-4 flex flex-wrap gap-6 text-sm">
                <div>
                  <p className="text-muted-foreground"><Bot className="inline size-3.5" /> Pictures analysed</p>
                  <p className="text-xl font-semibold tabular-nums">{data.pictures_analysed}</p>
                </div>
                <div>
                  <p className="text-muted-foreground">Failed analyses</p>
                  <p className="text-xl font-semibold tabular-nums">{data.ai_jobs_failed}</p>
                </div>
              </div>
              <Bars rows={data.ai_jobs} label={(r) => AI_LABELS[r.label] ?? r.label} empty="No analyses yet" />
            </Card>
          </div>

          <section className="mt-6 rounded-2xl border bg-card p-4 sm:p-5">
            <h2 className="flex items-center gap-2 font-semibold">
              <ScanSearch className="size-4 text-brand-strong" />
              Managers
            </h2>
            <div className="mt-3 overflow-x-auto">
              <table className="w-full min-w-[32rem] text-sm">
                <thead className="text-left text-xs text-muted-foreground">
                  <tr>
                    <th className="pb-2 font-normal">Manager</th>
                    <th className="pb-2 text-right font-normal">Properties</th>
                    <th className="pb-2 text-right font-normal">Inspections this month</th>
                    <th className="pb-2 text-right font-normal">Findings to review</th>
                    <th className="pb-2 text-right font-normal"><Hammer className="inline size-3.5" /> Quotes waiting</th>
                  </tr>
                </thead>
                <tbody className="tabular-nums">
                  {data.managers.map((m) => (
                    <tr key={m.id} className="border-t">
                      <td className="py-2 font-medium">{m.name}</td>
                      <td className="py-2 text-right">{m.properties}</td>
                      <td className="py-2 text-right">{m.inspections_this_month}</td>
                      <td className="py-2 text-right">{m.findings_to_review}</td>
                      <td className="py-2 text-right">{m.quotes_waiting}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}
    </AppShell>
  )
}
