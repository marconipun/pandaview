import { Hammer } from 'lucide-react'

import { ErrorState } from '@/components/common/ErrorState'
import { PageHeader } from '@/components/common/PageHeader'
import { AppShell } from '@/components/layout/AppShell'
import { QuoteRequestList } from '@/components/quotes/QuoteRequestList'
import { Skeleton } from '@/components/ui/skeleton'
import { useAuth } from '@/lib/auth'
import { useQuoteRequests } from '@/lib/queries'

const TEXT = {
  manager: {
    title: 'Trade quotes',
    description: 'Repairs you asked tradespeople to quote for.',
    empty: 'No quote requests yet. Open a completed inspection and press “Request quotes” on a finding.',
  },
  landlord: {
    title: 'Trade quotes',
    description: 'Quotes for repairs at your properties. You can accept one.',
    empty: 'No quotes for your properties yet.',
  },
  cto: {
    title: 'Trade quotes',
    description: 'Every quote request in the company. Read-only: managers and landlords decide.',
    empty: 'No quote requests in the company yet.',
  },
  trade: {
    title: 'Jobs to quote',
    description: 'Repairs you have been asked to quote for.',
    empty: 'No jobs yet. Property managers will send you requests here.',
  },
}

export function QuotesPage() {
  const { user } = useAuth()
  const { data = [], isPending, error, refetch } = useQuoteRequests()
  if (!user) return null
  const text = TEXT[user.role]

  return (
    <AppShell>
      <PageHeader title={text.title} description={text.description} />
      <div className="mt-8">
        {isPending ? (
          <Skeleton className="h-24 rounded-2xl" />
        ) : error ? (
          <ErrorState error={error} onRetry={() => refetch()} />
        ) : data.length ? (
          <QuoteRequestList items={data} isTrade={user.role === 'trade'} />
        ) : (
          <div className="flex flex-col items-center rounded-2xl border bg-card px-6 py-12 text-center">
            <Hammer className="size-8 text-brand-strong" />
            <p className="mt-3 max-w-sm text-muted-foreground">{text.empty}</p>
          </div>
        )}
      </div>
    </AppShell>
  )
}
