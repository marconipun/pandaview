import { useParams } from 'react-router-dom'

import { ErrorState } from '@/components/common/ErrorState'
import { PageHeader } from '@/components/common/PageHeader'
import { AppShell } from '@/components/layout/AppShell'
import { JobSummary } from '@/components/quotes/JobSummary'
import { QuoteComparison } from '@/components/quotes/QuoteComparison'
import { TradeJobView } from '@/components/quotes/TradeJobView'
import { Skeleton } from '@/components/ui/skeleton'
import { useAuth } from '@/lib/auth'
import { formatDate } from '@/lib/format'
import { useQuoteRequest } from '@/lib/queries'
import type { QuoteRequest, TradeJob } from '@/lib/types'

/** One quote request: the manager and landlord compare and accept; a tradesperson quotes. */
export function QuoteRequestPage() {
  const id = Number(useParams().id)
  const { user } = useAuth()
  const isTrade = user?.role === 'trade'
  const { data, isPending, error, refetch } = useQuoteRequest<QuoteRequest | TradeJob>(id)

  if (isPending) {
    return (
      <AppShell>
        <Skeleton className="h-10 w-72" />
        <Skeleton className="mt-8 h-64 rounded-2xl" />
      </AppShell>
    )
  }
  if (error) {
    return (
      <AppShell>
        <ErrorState error={error} onRetry={() => refetch()} />
      </AppShell>
    )
  }

  if (isTrade) {
    const job = data as TradeJob
    return (
      <AppShell>
        <PageHeader
          back={{ to: '/quotes', label: 'All jobs' }}
          eyebrow="Quote request"
          title={job.finding.item}
          description={`${job.property_name} · sent ${formatDate(job.created_at)}`}
        />
        <div className="mt-8">
          <TradeJobView job={job} />
        </div>
      </AppShell>
    )
  }

  const req = data as QuoteRequest
  return (
    <AppShell>
      <PageHeader
        back={{ to: `/inspections/${req.inspection_id}`, label: 'Back to the inspection' }}
        eyebrow="Trade quotes"
        title={req.finding.item}
        description={`${req.property_name} · requested ${formatDate(req.created_at)}`}
      />
      <div className="mt-8">
        <JobSummary finding={req.finding} note={req.note} neededBy={req.needed_by} />
      </div>
      <div className="mt-8">
        <QuoteComparison req={req} />
      </div>
    </AppShell>
  )
}
