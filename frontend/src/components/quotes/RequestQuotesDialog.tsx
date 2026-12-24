import { Check, HardHat } from 'lucide-react'
import { useState, type ReactNode } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { toast } from 'sonner'

import { FormField } from '@/components/common/FormField'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { errorMessage } from '@/lib/errors'
import { useRequestQuotes, useTrades } from '@/lib/queries'
import { tradeLabel } from '@/lib/types'
import { cn } from '@/lib/utils'

interface RequestQuotesDialogProps {
  findingId: number
  findingItem: string
  trigger: ReactNode
  /** Tradespeople already invited (when adding more). */
  invited?: number[]
}

/** The manager sends a finding to tradespeople for quotes. */
export function RequestQuotesDialog({ findingId, findingItem, trigger, invited = [] }: RequestQuotesDialogProps) {
  const [open, setOpen] = useState(false)
  const [chosen, setChosen] = useState<number[]>([])
  const [note, setNote] = useState('')
  const [neededBy, setNeededBy] = useState('')
  const { data: trades = [], isPending } = useTrades(open)
  const request = useRequestQuotes(findingId)
  const navigate = useNavigate()
  const adding = invited.length > 0
  const available = trades.filter((t) => !invited.includes(t.id))

  function toggle(id: number) {
    setChosen((c) => (c.includes(id) ? c.filter((x) => x !== id) : [...c, id]))
  }

  async function send() {
    try {
      const req = await request.mutateAsync({
        trade_ids: chosen,
        note: adding ? undefined : note.trim() || null,
        needed_by: adding ? undefined : neededBy || null,
      })
      setOpen(false)
      setChosen([])
      toast.success(chosen.length === 1 ? 'Request sent to 1 tradesperson' : `Request sent to ${chosen.length} tradespeople`)
      navigate(`/quotes/${req.id}`)
    } catch (err) {
      toast.error(errorMessage(err))
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>{trigger}</DialogTrigger>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle className="font-heading text-xl">{adding ? 'Invite more tradespeople' : 'Request quotes'}</DialogTitle>
          <DialogDescription>
            For “{findingItem}”. Each tradesperson sees this job only, and never the other prices.
          </DialogDescription>
        </DialogHeader>
        <div className="grid gap-4">
          <div role="group" aria-label="Tradespeople" className="grid gap-2">
            {isPending && <p className="text-sm text-muted-foreground">Loading tradespeople…</p>}
            {!isPending && trades.length === 0 && (
              <p className="text-sm text-muted-foreground">
                No tradespeople yet.{' '}
                <Link to="/people" className="font-medium text-brand-strong underline-offset-4 hover:underline">
                  Add them on the People page
                </Link>
                .
              </p>
            )}
            {!isPending && trades.length > 0 && available.length === 0 && (
              <p className="text-sm text-muted-foreground">Everyone has been invited already.</p>
            )}
            {available.map((t) => {
              const on = chosen.includes(t.id)
              return (
                <button
                  key={t.id}
                  type="button"
                  role="checkbox"
                  aria-checked={on}
                  onClick={() => toggle(t.id)}
                  className={cn(
                    'flex items-center gap-3 rounded-xl border p-3 text-left transition-all outline-none hover:border-brand/50 focus-visible:ring-3 focus-visible:ring-ring/40',
                    on && 'border-brand bg-brand-soft',
                  )}
                >
                  <span
                    className={cn(
                      'flex size-9 shrink-0 items-center justify-center rounded-lg',
                      on ? 'bg-brand text-brand-foreground' : 'bg-ink text-brand',
                    )}
                  >
                    {on ? <Check className="size-4" /> : <HardHat className="size-4" />}
                  </span>
                  <span>
                    <span className="block text-sm font-medium">{t.name}</span>
                    <span className="block text-xs text-muted-foreground">{tradeLabel(t)}</span>
                  </span>
                </button>
              )
            })}
          </div>
          {!adding && (
            <>
              <FormField id="quote-note" label="Note for the tradespeople (optional)" hint="e.g. access times or parking.">
                <Textarea id="quote-note" value={note} maxLength={500} onChange={(e) => setNote(e.target.value)} rows={2} />
              </FormField>
              <FormField id="quote-needed" label="Needed by (optional)">
                <Input id="quote-needed" type="date" value={neededBy} onChange={(e) => setNeededBy(e.target.value)} />
              </FormField>
            </>
          )}
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={() => setOpen(false)}>
            Cancel
          </Button>
          <Button onClick={send} disabled={!chosen.length || request.isPending}>
            {request.isPending ? 'Sending…' : 'Send request'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
