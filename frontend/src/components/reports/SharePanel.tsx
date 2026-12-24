import { Check, Copy, Link2, Plus, Share2 } from 'lucide-react'
import { useState } from 'react'
import { toast } from 'sonner'

import { ConfirmDialog } from '@/components/common/ConfirmDialog'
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
import { errorMessage } from '@/lib/errors'
import { formatDate } from '@/lib/format'
import { useCreateShareLink, useRevokeShareLink } from '@/lib/queries'
import type { Report, ShareLink, ShareLinkStatus } from '@/lib/types'
import { cn } from '@/lib/utils'

const DAYS = [7, 30, 90] as const
const STATUS_STYLE: Record<ShareLinkStatus, string> = {
  active: 'bg-brand-soft text-brand-strong',
  expired: 'bg-muted text-muted-foreground',
  revoked: 'bg-destructive/10 text-destructive',
}

const shareUrl = (token: string) => `${window.location.origin}/r/${token}`

function NewLinkDialog({ report }: { report: Report }) {
  const [open, setOpen] = useState(false)
  const [label, setLabel] = useState('')
  const [days, setDays] = useState<(typeof DAYS)[number]>(30)
  const [url, setUrl] = useState<string | null>(null)
  const [copied, setCopied] = useState(false)
  const create = useCreateShareLink(report.id)

  function reset(next: boolean) {
    setOpen(next)
    if (!next) {
      setUrl(null)
      setLabel('')
      setCopied(false)
    }
  }

  async function make() {
    try {
      const link = await create.mutateAsync({ label: label.trim() || undefined, days })
      setUrl(shareUrl(link.token))
    } catch (err) {
      toast.error(errorMessage(err))
    }
  }

  async function copy() {
    if (!url) return
    await navigator.clipboard.writeText(url)
    setCopied(true)
    toast.success('Link copied')
  }

  async function sendOn() {
    if (!url) return
    try {
      await navigator.share({ title: `Inspection report: ${report.property_name}`, url })
    } catch {
      /* closed the share sheet */
    }
  }

  return (
    <Dialog open={open} onOpenChange={reset}>
      <DialogTrigger asChild>
        <Button>
          <Plus />
          New share link
        </Button>
      </DialogTrigger>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle className="font-heading text-xl">{url ? 'Link ready' : 'Share this report'}</DialogTitle>
          <DialogDescription>
            {url
              ? 'Copy it now: for safety, the full link is shown only once. Anyone with it can read and sign the report until it expires or you revoke it.'
              : 'Makes a private, read-only link. No sign-in is needed to open it.'}
          </DialogDescription>
        </DialogHeader>
        {url ? (
          <div className="grid gap-3">
            <Input readOnly value={url} onFocus={(e) => e.target.select()} className="font-mono text-xs" />
            <div className="flex flex-wrap gap-2">
              <Button onClick={copy}>
                {copied ? <Check /> : <Copy />}
                {copied ? 'Copied' : 'Copy link'}
              </Button>
              {'share' in navigator && (
                <Button variant="outline" onClick={sendOn}>
                  <Share2 />
                  Send…
                </Button>
              )}
            </div>
          </div>
        ) : (
          <div className="grid gap-4">
            <FormField id="link-label" label="Who is it for? (optional)" hint="Only you see this, e.g. “Tenant” or “Leo Landlord”.">
              <Input id="link-label" value={label} maxLength={80} onChange={(e) => setLabel(e.target.value)} />
            </FormField>
            <div>
              <p className="mb-2 text-sm font-medium">Link works for</p>
              <div role="radiogroup" aria-label="Link works for" className="grid grid-cols-3 gap-2">
                {DAYS.map((d) => (
                  <button
                    key={d}
                    type="button"
                    role="radio"
                    aria-checked={days === d}
                    onClick={() => setDays(d)}
                    className={cn(
                      'rounded-xl border p-2.5 text-sm font-medium transition-colors outline-none hover:border-brand/50 focus-visible:ring-3 focus-visible:ring-ring/40',
                      days === d && 'border-brand bg-brand-soft',
                    )}
                  >
                    {d} days
                  </button>
                ))}
              </div>
            </div>
          </div>
        )}
        <DialogFooter>
          {url ? (
            <Button variant="outline" onClick={() => reset(false)}>
              Done
            </Button>
          ) : (
            <>
              <Button variant="outline" onClick={() => reset(false)}>
                Cancel
              </Button>
              <Button onClick={make} disabled={create.isPending}>
                {create.isPending ? 'Making link…' : 'Make link'}
              </Button>
            </>
          )}
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

function LinkRow({ link }: { link: ShareLink }) {
  const revoke = useRevokeShareLink()
  const detail = [
    link.status === 'active' ? `Expires ${formatDate(link.expires_at)}` : link.status === 'revoked' ? `Revoked ${formatDate(link.revoked_at!)}` : `Expired ${formatDate(link.expires_at)}`,
    link.open_count ? `opened ${link.open_count} time${link.open_count === 1 ? '' : 's'}, last ${formatDate(link.last_opened_at!)}` : 'not opened yet',
    link.signatures ? `${link.signatures} signature${link.signatures === 1 ? '' : 's'}` : null,
  ].filter(Boolean)

  return (
    <li className="flex flex-wrap items-center gap-3 py-3">
      <span className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-ink text-brand">
        <Link2 className="size-4" />
      </span>
      <div className="min-w-0 flex-1">
        <p className="flex flex-wrap items-center gap-2 font-medium">
          {link.label || `Link made ${formatDate(link.created_at)}`}
          <span className={cn('rounded-full px-2 py-0.5 text-[11px] font-semibold capitalize', STATUS_STYLE[link.status])}>
            {link.status}
          </span>
        </p>
        <p className="text-xs text-muted-foreground">{detail.join(' · ')}</p>
      </div>
      {link.status === 'active' && (
        <ConfirmDialog
          title="Revoke this link?"
          description="It stops working straight away. Signatures already made stay on the report."
          confirmLabel="Revoke link"
          trigger={
            <Button variant="outline" size="sm" className="text-destructive">
              Revoke
            </Button>
          }
          onConfirm={async () => {
            await revoke.mutateAsync(link.id)
            toast.success('Link revoked')
          }}
        />
      )}
    </li>
  )
}

/** The manager's list of share links: make a new one, see who opened and signed, revoke. */
export function SharePanel({ report }: { report: Report }) {
  const links = report.links ?? []
  return (
    <section className="rounded-2xl border bg-card p-5 sm:p-6 print:hidden">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="flex items-center gap-2 text-lg font-semibold">
            <Share2 className="size-5 text-brand-strong" />
            Share links
          </h2>
          <p className="text-sm text-muted-foreground">Private, read-only links for the landlord, tenant or agent.</p>
        </div>
        <NewLinkDialog report={report} />
      </div>
      {links.length ? (
        <ul className="mt-3 divide-y">
          {links.map((l) => (
            <LinkRow key={l.id} link={l} />
          ))}
        </ul>
      ) : (
        <p className="mt-4 text-sm text-muted-foreground">No links yet. Nothing is shared until you make one.</p>
      )}
    </section>
  )
}
