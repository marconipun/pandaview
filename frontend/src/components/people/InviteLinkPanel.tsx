import { Check, Copy, Share2 } from 'lucide-react'
import { useState } from 'react'
import { toast } from 'sonner'

import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { formatDate } from '@/lib/format'

const inviteUrl = (token: string) => `${window.location.origin}/welcome/${token}`

/** The one-time "set your password" link, shown once, with Copy and the phone's share sheet. */
export function InviteLinkPanel({ token, expiresAt, name }: { token: string; expiresAt: string; name: string }) {
  const url = inviteUrl(token)
  const [copied, setCopied] = useState(false)

  async function copy() {
    await navigator.clipboard.writeText(url)
    setCopied(true)
    toast.success('Link copied')
  }

  async function sendOn() {
    try {
      await navigator.share({ title: 'Your PandaView sign-in link', text: `Hi ${name}, here is your link to PandaView:`, url })
    } catch {
      /* closed the share sheet */
    }
  }

  return (
    <div className="grid gap-3">
      <Input readOnly value={url} onFocus={(e) => e.target.select()} className="font-mono text-xs" aria-label="Sign-in link" />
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
      <p className="text-xs text-muted-foreground">
        Works once, until {formatDate(expiresAt)}. {name} opens it, chooses a password and is signed in. You never see
        their password.
      </p>
    </div>
  )
}
