import { CheckCircle2, MapPin, MessageSquare, PoundSterling, XCircle } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { toast } from 'sonner'

import { ConfirmDialog } from '@/components/common/ConfirmDialog'
import { FormField } from '@/components/common/FormField'
import { JobSummary } from '@/components/quotes/JobSummary'
import { MessageThread } from '@/components/quotes/MessageThread'
import { ContactButtons, QuoteStatusBadge } from '@/components/quotes/QuoteBits'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { errorMessage } from '@/lib/errors'
import { formatMoney, formatDay } from '@/lib/format'
import { useSendQuote, useWithdrawQuote } from '@/lib/queries'
import type { TradeJob } from '@/lib/types'

function QuoteForm({ job, onDone }: { job: TradeJob; onDone: () => void }) {
  const q = job.quote?.status === 'submitted' ? job.quote : null
  const [amount, setAmount] = useState(q ? String(q.amount_pence / 100) : '')
  const [days, setDays] = useState(q ? String(q.days) : '1')
  const [start, setStart] = useState(q?.earliest_start ?? '')
  const [message, setMessage] = useState(q?.message ?? '')
  const send = useSendQuote(job.id)
  const pence = Math.round(Number(amount) * 100)
  const valid = pence > 0 && Number.isFinite(pence) && Number(days) >= 1

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (!valid) return
    try {
      await send.mutateAsync({ amount_pence: pence, days: Number(days), earliest_start: start || null, message: message.trim() || null })
      toast.success(q ? 'Quote updated' : 'Quote sent')
      onDone()
    } catch (err) {
      toast.error(errorMessage(err))
    }
  }

  return (
    <form onSubmit={submit} className="grid gap-4">
      <div className="grid gap-4 sm:grid-cols-3">
        <FormField id="q-amount" label="Price (£, total)">
          <div className="relative">
            <PoundSterling className="pointer-events-none absolute top-1/2 left-2.5 size-4 -translate-y-1/2 text-muted-foreground" />
            <Input
              id="q-amount"
              inputMode="decimal"
              type="number"
              min="0.01"
              step="0.01"
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
              className="pl-8"
              required
            />
          </div>
        </FormField>
        <FormField id="q-days" label="Days to do it">
          <Input id="q-days" type="number" min="1" max="365" value={days} onChange={(e) => setDays(e.target.value)} required />
        </FormField>
        <FormField id="q-start" label="Earliest start (optional)">
          <Input id="q-start" type="date" value={start} onChange={(e) => setStart(e.target.value)} />
        </FormField>
      </div>
      <FormField id="q-message" label="Message (optional)" hint="What's included: parts, labour, guarantee…">
        <Textarea id="q-message" rows={3} maxLength={1000} value={message} onChange={(e) => setMessage(e.target.value)} />
      </FormField>
      <div className="flex flex-wrap gap-2">
        <Button type="submit" size="lg" className="h-11 px-5" disabled={!valid || send.isPending}>
          {send.isPending ? 'Sending…' : q ? 'Update quote' : 'Send quote'}
        </Button>
        {q && (
          <Button type="button" variant="ghost" size="lg" className="h-11" onClick={onDone}>
            Cancel
          </Button>
        )}
      </div>
    </form>
  )
}

/** The tradesperson's view of one job: the issue, their quote, and messages with the manager. */
export function TradeJobView({ job }: { job: TradeJob }) {
  const withdraw = useWithdrawQuote(job.id)
  const live = job.quote?.status === 'submitted'
  const [editing, setEditing] = useState(!live && job.status === 'open')
  const q = job.quote

  return (
    <div className="grid gap-6">
      {job.outcome === 'accepted' && (
        <div className="flex gap-3 rounded-2xl bg-ink p-5 text-ink-foreground">
          <CheckCircle2 className="size-7 shrink-0 text-brand" />
          <div>
            <p className="font-semibold">Your quote was accepted. Please arrange the work with {job.manager.name}.</p>
            {job.address && (
              <p className="mt-1 flex items-center gap-1.5 text-sm text-ink-foreground/80">
                <MapPin className="size-4" />
                {job.address}
              </p>
            )}
          </div>
        </div>
      )}
      {job.outcome === 'declined' && (
        <div className="flex gap-3 rounded-2xl border bg-muted p-5">
          <XCircle className="size-6 shrink-0 text-muted-foreground" />
          <p>Another quote was chosen for this job. Thank you for quoting.</p>
        </div>
      )}

      <JobSummary finding={job.finding} note={job.note} neededBy={job.needed_by} />

      <section className="rounded-2xl border bg-card p-5 sm:p-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-lg font-semibold">Your quote</h2>
          {q && <QuoteStatusBadge status={q.status} />}
        </div>
        {editing ? (
          <div className="mt-4">
            <QuoteForm job={job} onDone={() => setEditing(false)} />
          </div>
        ) : q && q.status !== 'withdrawn' ? (
          <div className="mt-3">
            <p className="font-heading text-3xl font-bold tabular-nums">{formatMoney(q.amount_pence)}</p>
            <p className="mt-1 text-sm text-muted-foreground">
              {q.days} day{q.days === 1 ? '' : 's'}
              {q.earliest_start && ` · can start ${formatDay(q.earliest_start)}`}
            </p>
            {q.message && <p className="mt-3 rounded-xl bg-muted p-3 text-sm whitespace-pre-wrap">{q.message}</p>}
            {live && job.status === 'open' && (
              <div className="mt-4 flex flex-wrap gap-2">
                <Button variant="outline" onClick={() => setEditing(true)}>
                  Change quote
                </Button>
                <ConfirmDialog
                  title="Withdraw your quote?"
                  description="The manager will see it as withdrawn. You can send a new quote while the job is open."
                  confirmLabel="Withdraw quote"
                  trigger={<Button variant="ghost">Withdraw</Button>}
                  onConfirm={async () => {
                    try {
                      await withdraw.mutateAsync()
                      toast.success('Quote withdrawn')
                    } catch (err) {
                      toast.error(errorMessage(err))
                    }
                  }}
                />
              </div>
            )}
          </div>
        ) : (
          <div className="mt-3">
            <p className="text-sm text-muted-foreground">
              {q?.status === 'withdrawn' ? 'You withdrew your quote.' : 'You haven’t quoted.'}
            </p>
            {job.status === 'open' && (
              <Button className="mt-3" onClick={() => setEditing(true)}>
                Send a quote
              </Button>
            )}
          </div>
        )}
      </section>

      <section className="rounded-2xl border bg-card p-5 sm:p-6">
        <h2 className="flex items-center gap-2 text-lg font-semibold">
          <MessageSquare className="size-5 text-brand-strong" />
          Questions for {job.manager.name}
        </h2>
        <p className="text-sm text-muted-foreground">The property manager who sent this job.</p>
        <ContactButtons person={job.manager} className="mt-3" />
        <div className="mt-4">
          <MessageThread
            requestId={job.id}
            messages={job.messages}
            meIsTrade
            canWrite
            emptyText="Ask about access, parts or anything else."
          />
        </div>
      </section>
    </div>
  )
}
