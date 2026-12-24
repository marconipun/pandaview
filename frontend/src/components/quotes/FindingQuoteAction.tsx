import { ArrowRight, Hammer } from 'lucide-react'
import { Link } from 'react-router-dom'

import { FindingStatusBadge } from '@/components/quotes/QuoteBits'
import { RequestQuotesDialog } from '@/components/quotes/RequestQuotesDialog'
import { Button } from '@/components/ui/button'
import type { Finding } from '@/lib/types'

/** Under a finding of a completed inspection: its repair status and quotes. */
export function FindingQuoteAction({ finding: f, isManager }: { finding: Finding; isManager: boolean }) {
  return (
    <div className="mt-2 flex flex-wrap items-center gap-2">
      <FindingStatusBadge status={f.status} />
      {f.quote_request_id ? (
        <Button variant="outline" size="sm" asChild>
          <Link to={`/quotes/${f.quote_request_id}`}>
            View quotes
            <ArrowRight />
          </Link>
        </Button>
      ) : (
        isManager &&
        f.status === 'open' && (
          <RequestQuotesDialog
            findingId={f.id}
            findingItem={f.item}
            trigger={
              <Button size="sm">
                <Hammer />
                Request quotes
              </Button>
            }
          />
        )
      )}
    </div>
  )
}
