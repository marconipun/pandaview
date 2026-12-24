import { HardHat, KeyRound } from 'lucide-react'
import { useState, type FormEvent, type ReactNode } from 'react'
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
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Textarea } from '@/components/ui/textarea'
import { errorMessage } from '@/lib/errors'
import { useAddPerson, useUpdatePerson } from '@/lib/queries'
import { TRADE_TYPE_LABELS, type PersonCreated, type PersonInput, type PersonRow } from '@/lib/types'
import { cn } from '@/lib/utils'

import { InviteLinkPanel } from './InviteLinkPanel'

const ROLES = [
  { value: 'landlord', label: 'Landlord', hint: 'Sees their properties and reports', icon: KeyRound },
  { value: 'trade', label: 'Tradesperson', hint: 'Quotes for repairs you send', icon: HardHat },
] as const

interface PersonFormDialogProps {
  trigger?: ReactNode
  /** Edit this person; without it the dialog adds someone. */
  person?: PersonRow
  open?: boolean
  onOpenChange?: (open: boolean) => void
  defaultRole?: PersonInput['role']
}

/** Add a landlord or tradesperson, or edit one (all details while they are still invited, otherwise just your note). */
export function PersonFormDialog({ trigger, person, open: openProp, onOpenChange, defaultRole = 'trade' }: PersonFormDialogProps) {
  const [openState, setOpenState] = useState(false)
  const open = openProp ?? openState
  const editing = !!person
  const details = !editing || person.can_edit
  const [role, setRole] = useState<PersonInput['role']>(person?.role ?? defaultRole)
  const [name, setName] = useState(person?.name ?? '')
  const [email, setEmail] = useState(person?.email ?? '')
  const [phone, setPhone] = useState(person?.phone ?? '')
  const [trade, setTrade] = useState(person?.trade_type ?? 'plumbing')
  const [note, setNote] = useState(person?.note ?? '')
  const [created, setCreated] = useState<PersonCreated | null>(null)
  const add = useAddPerson()
  const update = useUpdatePerson()
  const busy = add.isPending || update.isPending

  function setOpen(next: boolean) {
    if (!next) {
      setCreated(null)
      if (!editing) {
        setName('')
        setEmail('')
        setPhone('')
        setNote('')
      }
    }
    onOpenChange?.(next)
    setOpenState(next)
  }

  async function submit(e: FormEvent) {
    e.preventDefault()
    try {
      if (editing) {
        await update.mutateAsync(
          details
            ? { id: person.id, name: name.trim(), email: email.trim(), phone: phone.trim() || null, trade_type: person.role === 'trade' ? trade : null, note: note.trim() || null }
            : { id: person.id, note: note.trim() || null },
        )
        toast.success('Saved')
        setOpen(false)
        return
      }
      const res = await add.mutateAsync({
        role,
        name: name.trim(),
        email: email.trim(),
        phone: phone.trim() || null,
        trade_type: role === 'trade' ? trade : null,
        note: note.trim() || null,
      })
      if (res.invite_token) {
        setCreated(res)
      } else {
        toast.success(`${res.person.name} already uses PandaView and is now in your people`)
        setOpen(false)
      }
    } catch (err) {
      toast.error(errorMessage(err))
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      {trigger && <DialogTrigger asChild>{trigger}</DialogTrigger>}
      <DialogContent className="max-h-[90svh] overflow-y-auto sm:max-w-md">
        <DialogHeader>
          <DialogTitle className="font-heading text-xl">
            {created ? 'Send them their link' : editing ? `Edit ${person.name}` : 'Add a person'}
          </DialogTitle>
          <DialogDescription>
            {created
              ? `${created.person.name} is in your people. Copy the link now and send it however you like: it is shown only once.`
              : editing && !details
                ? 'They manage their own name, email and phone now. You can keep a private note.'
                : 'They get a one-time link to set their own password. Nothing is emailed by PandaView.'}
          </DialogDescription>
        </DialogHeader>

        {created?.invite_token && created.invite_expires_at ? (
          <>
            <InviteLinkPanel token={created.invite_token} expiresAt={created.invite_expires_at} name={created.person.name} />
            <DialogFooter>
              <Button variant="outline" onClick={() => setOpen(false)}>
                Done
              </Button>
            </DialogFooter>
          </>
        ) : (
          <form onSubmit={submit} className="grid gap-4">
            {!editing && (
              <div role="radiogroup" aria-label="Role" className="grid grid-cols-2 gap-2">
                {ROLES.map(({ value, label, hint, icon: Icon }) => (
                  <button
                    key={value}
                    type="button"
                    role="radio"
                    aria-checked={role === value}
                    onClick={() => setRole(value)}
                    className={cn(
                      'flex flex-col items-start gap-1 rounded-xl border p-3 text-left transition-colors outline-none hover:border-brand/50 focus-visible:ring-3 focus-visible:ring-ring/40',
                      role === value && 'border-brand bg-brand-soft',
                    )}
                  >
                    <Icon className="size-4 text-brand-strong" />
                    <span className="text-sm font-medium">{label}</span>
                    <span className="text-xs text-muted-foreground">{hint}</span>
                  </button>
                ))}
              </div>
            )}
            {details && (
              <>
                <FormField id="person-name" label="Name">
                  <Input id="person-name" required maxLength={120} value={name} onChange={(e) => setName(e.target.value)} autoComplete="off" />
                </FormField>
                <FormField id="person-email" label="Email" hint={editing ? undefined : 'Their sign-in. If they already use PandaView, they are simply added to your people.'}>
                  <Input id="person-email" type="email" required maxLength={255} value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="off" />
                </FormField>
                <FormField id="person-phone" label="Phone (optional)">
                  <Input id="person-phone" type="tel" maxLength={40} value={phone} onChange={(e) => setPhone(e.target.value)} autoComplete="off" />
                </FormField>
                {(editing ? person.role : role) === 'trade' && (
                  <FormField id="person-trade" label="Trade">
                    <Select value={trade} onValueChange={setTrade}>
                      <SelectTrigger id="person-trade" className="w-full">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        {Object.entries(TRADE_TYPE_LABELS).map(([value, label]) => (
                          <SelectItem key={value} value={value}>
                            {label}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </FormField>
                )}
              </>
            )}
            <FormField id="person-note" label="Your note (optional)" hint="Only you see this, e.g. “Prefers texts” or “Covers Leeds”.">
              <Textarea id="person-note" maxLength={300} rows={2} value={note} onChange={(e) => setNote(e.target.value)} />
            </FormField>
            <DialogFooter>
              <Button type="button" variant="outline" onClick={() => setOpen(false)}>
                Cancel
              </Button>
              <Button type="submit" disabled={busy}>
                {editing ? 'Save' : 'Add person'}
              </Button>
            </DialogFooter>
          </form>
        )}
      </DialogContent>
    </Dialog>
  )
}
