import { HardHat, KeyRound, Link2, Mail, MoreHorizontal, Pause, Pencil, Phone, Play, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { toast } from 'sonner'

import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { errorMessage } from '@/lib/errors'
import { useNewInviteLink, usePausePerson, useRemovePerson } from '@/lib/queries'
import { PERSON_STATUS_LABELS, tradeLabel, type InviteLink, type PersonRow, type PersonStatus } from '@/lib/types'
import { cn } from '@/lib/utils'

import { InviteLinkPanel } from './InviteLinkPanel'
import { PersonFormDialog } from './PersonFormDialog'

const STATUS_STYLE: Record<PersonStatus, string> = {
  invited: 'bg-warning/18 text-[oklch(0.45_0.12_70)]',
  active: 'bg-brand-soft text-brand-strong',
  paused: 'bg-muted text-muted-foreground',
}

const STATUS_HINT: Record<PersonStatus, string> = {
  invited: 'Hasn’t set a password yet',
  active: '',
  paused: 'Paused: hidden from your lists and your jobs',
}

/** One landlord or tradesperson on the People page, with their actions in a menu. */
export function PersonCard({ person }: { person: PersonRow }) {
  const [editing, setEditing] = useState(false)
  const [removing, setRemoving] = useState(false)
  const [link, setLink] = useState<InviteLink | null>(null)
  const newLink = useNewInviteLink()
  const pause = usePausePerson()
  const remove = useRemovePerson()
  const Icon = person.role === 'landlord' ? KeyRound : HardHat
  const linked = person.properties.length > 0
  const paused = person.status === 'paused'

  async function makeLink() {
    try {
      setLink(await newLink.mutateAsync(person.id))
    } catch (err) {
      toast.error(errorMessage(err))
    }
  }

  async function togglePause() {
    try {
      await pause.mutateAsync({ id: person.id, pause: !paused })
      toast.success(paused ? `${person.name} is back in your lists` : `${person.name} is paused`)
    } catch (err) {
      toast.error(errorMessage(err))
    }
  }

  async function confirmRemove() {
    try {
      await remove.mutateAsync(person.id)
      setRemoving(false)
      toast.success(`${person.name} removed from your people`)
    } catch (err) {
      toast.error(errorMessage(err))
    }
  }

  return (
    <li className={cn('flex gap-3 rounded-2xl border bg-card p-4', paused && 'opacity-70')}>
      <span className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-ink text-brand">
        <Icon className="size-4" />
      </span>
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2">
          <p className="font-medium break-words">{person.name}</p>
          <span className={cn('rounded-full px-2 py-0.5 text-[11px] font-semibold', STATUS_STYLE[person.status])}>
            {PERSON_STATUS_LABELS[person.status]}
          </span>
        </div>
        <p className="text-xs text-muted-foreground">
          {person.role === 'trade' ? tradeLabel(person) : 'Landlord'}
          {STATUS_HINT[person.status] && ` · ${STATUS_HINT[person.status]}`}
        </p>
        <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-sm">
          <a href={`mailto:${person.email}`} className="inline-flex min-w-0 items-center gap-1.5 text-brand-strong hover:underline">
            <Mail className="size-3.5 shrink-0" />
            <span className="truncate">{person.email}</span>
          </a>
          {person.phone && (
            <a href={`tel:${person.phone.replace(/\s/g, '')}`} className="inline-flex items-center gap-1.5 text-brand-strong hover:underline">
              <Phone className="size-3.5" />
              {person.phone}
            </a>
          )}
        </div>
        {linked && <p className="mt-2 text-xs text-muted-foreground">Landlord of {person.properties.join(', ')}</p>}
        {person.note && <p className="mt-2 rounded-lg bg-muted px-2.5 py-1.5 text-xs">{person.note}</p>}
      </div>

      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <Button size="icon" variant="ghost" aria-label={`Actions for ${person.name}`}>
            <MoreHorizontal />
          </Button>
        </DropdownMenuTrigger>
        <DropdownMenuContent align="end" className="w-56">
          <DropdownMenuItem onSelect={() => setEditing(true)}>
            <Pencil />
            {person.can_edit ? 'Edit details' : 'Edit your note'}
          </DropdownMenuItem>
          {person.can_edit && (
            <DropdownMenuItem onSelect={makeLink} disabled={newLink.isPending}>
              <Link2 />
              New sign-in link
            </DropdownMenuItem>
          )}
          <DropdownMenuItem onSelect={togglePause} disabled={pause.isPending || (!paused && linked)}>
            {paused ? <Play /> : <Pause />}
            {paused ? 'Resume' : linked ? 'Pause (unlink properties first)' : 'Pause'}
          </DropdownMenuItem>
          <DropdownMenuSeparator />
          <DropdownMenuItem variant="destructive" disabled={linked} onSelect={() => setRemoving(true)}>
            <Trash2 />
            {linked ? 'Remove (unlink properties first)' : 'Remove from my people'}
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>

      {editing && <PersonFormDialog person={person} open onOpenChange={setEditing} />}

      <Dialog open={!!link} onOpenChange={(o) => !o && setLink(null)}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle className="font-heading text-xl">New sign-in link</DialogTitle>
            <DialogDescription>The old link no longer works. Copy this one now: it is shown only once.</DialogDescription>
          </DialogHeader>
          {link && <InviteLinkPanel token={link.invite_token} expiresAt={link.invite_expires_at} name={person.name} />}
          <DialogFooter>
            <Button variant="outline" onClick={() => setLink(null)}>
              Done
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <Dialog open={removing} onOpenChange={setRemoving}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle className="font-heading text-xl">Remove {person.name}?</DialogTitle>
            <DialogDescription>
              They leave your lists and can no longer see your jobs. Their PandaView account stays, along with their
              past quotes and signatures. You can add them again later.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setRemoving(false)}>
              Cancel
            </Button>
            <Button variant="destructive" onClick={confirmRemove} disabled={remove.isPending}>
              Remove
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </li>
  )
}
