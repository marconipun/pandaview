import { Send } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { toast } from 'sonner'

import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { errorMessage } from '@/lib/errors'
import { useSendQuoteMessage } from '@/lib/queries'
import type { QuoteMessage } from '@/lib/types'
import { cn } from '@/lib/utils'

interface MessageThreadProps {
  requestId: number
  messages: QuoteMessage[]
  /** Whose side "me" is: the tradesperson's messages are on the right for them, left for the manager. */
  meIsTrade: boolean
  /** The manager writes to one tradesperson. */
  tradeId?: number
  canWrite: boolean
  emptyText?: string
}

function when(iso: string) {
  const d = new Date(/[zZ]|[+-]\d\d:?\d\d$/.test(iso) ? iso : `${iso}Z`)
  return d.toLocaleString(undefined, { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })
}

/** Messages between the manager and one tradesperson about a job. */
export function MessageThread({ requestId, messages, meIsTrade, tradeId, canWrite, emptyText }: MessageThreadProps) {
  const [text, setText] = useState('')
  const send = useSendQuoteMessage(requestId)

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (!text.trim()) return
    try {
      await send.mutateAsync({ body: text.trim(), trade_id: tradeId })
      setText('')
    } catch (err) {
      toast.error(errorMessage(err))
    }
  }

  return (
    <div>
      {messages.length ? (
        <ul className="space-y-2">
          {messages.map((m) => {
            const mine = m.from_trade === meIsTrade
            return (
              <li key={m.id} className={cn('flex', mine ? 'justify-end' : 'justify-start')}>
                <div className={cn('max-w-[85%] rounded-2xl px-3 py-2 text-sm', mine ? 'bg-ink text-ink-foreground' : 'bg-muted')}>
                  <p className="whitespace-pre-wrap">{m.body}</p>
                  <p className={cn('mt-1 text-[11px]', mine ? 'text-ink-foreground/60' : 'text-muted-foreground')}>
                    {m.sender_name} · {when(m.created_at)}
                  </p>
                </div>
              </li>
            )
          })}
        </ul>
      ) : (
        <p className="text-sm text-muted-foreground">{emptyText ?? 'No messages yet.'}</p>
      )}
      {canWrite && (
        <form onSubmit={submit} className="mt-3 flex items-end gap-2">
          <Textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Write a message…"
            maxLength={1000}
            rows={1}
            className="min-h-10 flex-1 resize-none"
            aria-label="Message"
          />
          <Button type="submit" size="icon-lg" disabled={!text.trim() || send.isPending} aria-label="Send message">
            <Send />
          </Button>
        </form>
      )}
    </div>
  )
}
