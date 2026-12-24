import { CheckCircle2, MessageSquare, Star, UserPlus } from 'lucide-react'
import { useState } from 'react'
import { toast } from 'sonner'

import { ConfirmDialog } from '@/components/common/ConfirmDialog'
import { MessageThread } from '@/components/quotes/MessageThread'
import { ContactButtons, QuoteStatusBadge, RecommendedBadge } from '@/components/quotes/QuoteBits'
import { RequestQuotesDialog } from '@/components/quotes/RequestQuotesDialog'
import { Button } from '@/components/ui/button'
import { errorMessage } from '@/lib/errors'
import { formatDate, formatMoney, formatDay } from '@/lib/format'
import { useAcceptQuote, useRecommendQuote, useResolveFinding } from '@/lib/queries'
import { tradeLabel, type QuoteInvite, type QuoteRequest } from '@/lib/types'
import { cn } from '@/lib/utils'

function InviteCard({ req, inv, cheapest }: { req: QuoteRequest; inv: QuoteInvite; cheapest: boolean }) {
  const [talk, setTalk] = useState(inv.messages.length > 0)
  const accept = useAcceptQuote()
  const recommend = useRecommendQuote()
  const q = inv.quote
  const live = q && (q.status === 'submitted' || q.status === 'accepted')
  const shown = q && q.status !== 'withdrawn'  // declined quotes still show their price

  async function toggleRecommended() {
    try {
      await recommend.mutateAsync(q!.id)
    } catch (err) {
      toast.error(errorMessage(err))
    }
  }

  return (
    <li
      className={cn(
        'flex flex-col rounded-2xl border bg-card p-5',
        q?.status === 'accepted' && 'border-brand ring-2 ring-brand/40',
        !live && 'bg-muted/40',
      )}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="font-semibold">{inv.trade.name}</p>
          <p className="text-sm text-muted-foreground">{tradeLabel(inv.trade)}</p>
        </div>
        <div className="flex flex-wrap justify-end gap-1.5">
          {q?.recommended && <RecommendedBadge />}
          {q && <QuoteStatusBadge status={q.status} />}
        </div>
      </div>

      {q && shown ? (
        <>
          <p className="mt-4 flex items-baseline gap-2">
            <span className="font-heading text-3xl font-bold tabular-nums">{formatMoney(q.amount_pence)}</span>
            {cheapest && req.status === 'open' && <span className="text-xs font-medium text-brand-strong">Lowest price</span>}
          </p>
          <dl className="mt-3 grid grid-cols-2 gap-2 text-sm">
            <div>
              <dt className="text-muted-foreground">Time to do it</dt>
              <dd className="font-medium">
                {q.days} day{q.days === 1 ? '' : 's'}
              </dd>
            </div>
            <div>
              <dt className="text-muted-foreground">Can start</dt>
              <dd className="font-medium">{q.earliest_start ? formatDay(q.earliest_start) : 'Not given'}</dd>
            </div>
          </dl>
          {q.message && <p className="mt-3 rounded-xl bg-muted p-3 text-sm whitespace-pre-wrap">{q.message}</p>}
          <p className="mt-2 text-xs text-muted-foreground">
            Sent {formatDate(q.created_at)}
            {q.updated_at.slice(0, 16) !== q.created_at.slice(0, 16) && ` · updated ${formatDate(q.updated_at)}`}
          </p>
        </>
      ) : (
        <p className="mt-4 text-sm text-muted-foreground">
          {q?.status === 'withdrawn' ? 'They withdrew their quote.' : 'Waiting for their quote.'}
        </p>
      )}

      <ContactButtons person={inv.trade} className="mt-4" />

      {(req.can_accept || req.can_manage) && q?.status === 'submitted' && req.status === 'open' && (
        <div className="mt-4 flex flex-wrap gap-2">
          {req.can_accept && (
            <ConfirmDialog
              title={`Accept ${inv.trade.name}’s quote?`}
              description={`${formatMoney(q.amount_pence)} for “${req.finding.item}”. The other quotes will be declined, and ${inv.trade.name} gets the address. This can’t be undone.`}
              confirmLabel="Accept quote"
              confirmVariant="default"
              trigger={
                <Button>
                  <CheckCircle2 />
                  Accept
                </Button>
              }
              onConfirm={async () => {
                try {
                  await accept.mutateAsync(q.id)
                  toast.success(`${inv.trade.name}’s quote accepted`)
                } catch (err) {
                  toast.error(errorMessage(err))
                }
              }}
            />
          )}
          {req.can_manage && (
            <Button variant="outline" onClick={toggleRecommended} disabled={recommend.isPending}>
              <Star className={cn(q.recommended && 'fill-current')} />
              {q.recommended ? 'Unmark' : 'Recommend'}
            </Button>
          )}
        </div>
      )}

      <div className="mt-4 border-t pt-1 sm:pt-3">
        <button
          type="button"
          onClick={() => setTalk((t) => !t)}
          className="inline-flex min-h-10 items-center gap-1.5 text-sm sm:min-h-0 font-medium text-brand-strong hover:underline"
          aria-expanded={talk}
        >
          <MessageSquare className="size-4" />
          Messages{inv.messages.length ? ` (${inv.messages.length})` : ''}
        </button>
        {talk && (
          <div className="mt-3">
            <MessageThread
              requestId={req.id}
              messages={inv.messages}
              meIsTrade={false}
              tradeId={inv.trade.id}
              canWrite={req.can_manage}
              emptyText={req.can_manage ? `Ask ${inv.trade.name.split(' ')[0]} a question.` : 'No messages.'}
            />
          </div>
        )}
      </div>
    </li>
  )
}

/** The manager and landlord compare quotes side by side, cheapest first, and accept one. */
export function QuoteComparison({ req }: { req: QuoteRequest }) {
  const resolve = useResolveFinding()
  const live = req.invites.filter((i) => i.quote && (i.quote.status === 'submitted' || i.quote.status === 'accepted'))
  const lowest = Math.min(...live.map((i) => i.quote!.amount_pence))
  const accepted = req.invites.find((i) => i.quote?.status === 'accepted')

  return (
    <section>
      {accepted ? (
        <div className="mb-4 flex flex-col gap-3 rounded-2xl bg-ink p-5 text-ink-foreground sm:flex-row sm:items-center">
          <CheckCircle2 className="size-8 shrink-0 text-brand" />
          <div className="min-w-0 flex-1">
            <p className="font-semibold">
              {accepted.trade.name}’s quote of {formatMoney(accepted.quote!.amount_pence)} was accepted
            </p>
            <p className="text-sm text-ink-foreground/75">
              By {req.accepted_by_name ?? 'a former user'}
              {req.accepted_at && ` on ${formatDate(req.accepted_at)}`}.{' '}
              {req.finding_status === 'resolved'
                ? 'The work is marked done.'
                : req.can_manage
                  ? 'Mark the finding resolved when the work is done.'
                  : 'The manager marks it resolved when the work is done.'}
            </p>
          </div>
          {req.can_manage && req.finding_status === 'quote_accepted' && (
            <Button
              className="h-10 px-4"
              disabled={resolve.isPending}
              onClick={async () => {
                try {
                  await resolve.mutateAsync(req.finding.id)
                  toast.success('Marked resolved')
                } catch (err) {
                  toast.error(errorMessage(err))
                }
              }}
            >
              Mark resolved
            </Button>
          )}
        </div>
      ) : (
        <div className="mb-4 flex flex-wrap items-end justify-between gap-3">
          <div>
            <h2 className="text-lg font-semibold">Quotes</h2>
            <p className="text-sm text-muted-foreground">
              {live.length
                ? `${live.length} of ${req.invites.length} ${req.invites.length === 1 ? 'tradesperson has' : 'tradespeople have'} quoted, cheapest first.${req.can_accept ? ' Accept the one you want; the others are declined.' : ''}`
                : `Sent to ${req.invites.length === 1 ? '1 tradesperson' : `${req.invites.length} tradespeople`}. Their quotes appear here.`}
            </p>
          </div>
          {req.can_manage && (
            <RequestQuotesDialog
              findingId={req.finding.id}
              findingItem={req.finding.item}
              invited={req.invites.map((i) => i.trade.id)}
              trigger={
                <Button variant="outline">
                  <UserPlus />
                  Invite more
                </Button>
              }
            />
          )}
        </div>
      )}
      <ul className="grid gap-4 md:grid-cols-2">
        {req.invites.map((inv) => (
          <InviteCard
            key={inv.trade.id}
            req={req}
            inv={inv}
            cheapest={live.length > 1 && inv.quote?.amount_pence === lowest && inv.quote.status === 'submitted'}
          />
        ))}
      </ul>
    </section>
  )
}
