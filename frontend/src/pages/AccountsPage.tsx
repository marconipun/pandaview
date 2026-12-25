import { Ban, Lock, Play, ShieldCheck, UserPlus } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { toast } from 'sonner'

import { ConfirmDialog } from '@/components/common/ConfirmDialog'
import { ErrorState } from '@/components/common/ErrorState'
import { FormField } from '@/components/common/FormField'
import { PageHeader } from '@/components/common/PageHeader'
import { AppShell } from '@/components/layout/AppShell'
import { InviteLinkPanel } from '@/components/people/InviteLinkPanel'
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
import { Skeleton } from '@/components/ui/skeleton'
import { errorMessage } from '@/lib/errors'
import { formatDate } from '@/lib/format'
import { useAccounts, useAddManager, useSuspendAccount } from '@/lib/queries'
import { ROLE_LABELS, type Account, type AccountStatus, type ManagerCreated } from '@/lib/types'
import { cn } from '@/lib/utils'

const STATUS_STYLE: Record<AccountStatus, string> = {
  active: 'bg-brand-soft text-brand-strong',
  invited: 'bg-warning/18 text-[oklch(0.45_0.12_70)]',
  suspended: 'bg-destructive/10 text-destructive',
}
const STATUS_LABEL: Record<AccountStatus, string> = { active: 'Active', invited: 'Invited', suspended: 'Suspended' }

function AddManagerDialog({ disabled }: { disabled: boolean }) {
  const [open, setOpen] = useState(false)
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [phone, setPhone] = useState('')
  const [created, setCreated] = useState<ManagerCreated | null>(null)
  const add = useAddManager()

  function change(next: boolean) {
    setOpen(next)
    if (!next) {
      setCreated(null)
      setName('')
      setEmail('')
      setPhone('')
    }
  }

  async function submit(e: FormEvent) {
    e.preventDefault()
    try {
      setCreated(await add.mutateAsync({ name: name.trim(), email: email.trim(), phone: phone.trim() || null }))
    } catch (err) {
      toast.error(errorMessage(err))
    }
  }

  return (
    <Dialog open={open} onOpenChange={change}>
      <DialogTrigger asChild>
        <Button size="lg" disabled={disabled} title={disabled ? 'Disabled in the demo' : undefined}>
          <UserPlus />
          Add manager
        </Button>
      </DialogTrigger>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle className="font-heading text-xl">{created ? 'Send them their link' : 'Add a property manager'}</DialogTitle>
          <DialogDescription>
            {created
              ? `${created.account.name} can now set a password. Copy the link now: it is shown only once.`
              : 'They get a one-time link to set their own password, then manage their own properties and people.'}
          </DialogDescription>
        </DialogHeader>
        {created ? (
          <>
            <InviteLinkPanel token={created.invite_token} expiresAt={created.invite_expires_at} name={created.account.name} />
            <DialogFooter>
              <Button variant="outline" onClick={() => change(false)}>
                Done
              </Button>
            </DialogFooter>
          </>
        ) : (
          <form onSubmit={submit} className="grid gap-4">
            <FormField id="mgr-name" label="Name">
              <Input id="mgr-name" required maxLength={120} value={name} onChange={(e) => setName(e.target.value)} autoComplete="off" />
            </FormField>
            <FormField id="mgr-email" label="Email" hint="Their sign-in.">
              <Input id="mgr-email" type="email" required maxLength={255} value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="off" />
            </FormField>
            <FormField id="mgr-phone" label="Phone (optional)">
              <Input id="mgr-phone" type="tel" maxLength={40} value={phone} onChange={(e) => setPhone(e.target.value)} autoComplete="off" />
            </FormField>
            <DialogFooter>
              <Button type="button" variant="outline" onClick={() => change(false)}>
                Cancel
              </Button>
              <Button type="submit" disabled={add.isPending}>
                Add manager
              </Button>
            </DialogFooter>
          </form>
        )}
      </DialogContent>
    </Dialog>
  )
}

function AccountItem({ account, canManage }: { account: Account; canManage: boolean }) {
  const toggle = useSuspendAccount()
  const suspended = account.status === 'suspended'
  const why = !canManage
    ? 'Disabled in the demo'
    : account.role === 'cto'
      ? 'CTO accounts can’t be suspended'
      : account.is_demo
        ? 'Demo accounts can’t be suspended'
        : undefined

  async function run() {
    await toggle.mutateAsync({ id: account.id, suspend: !suspended })
    toast.success(suspended ? `${account.name} can sign in again` : `${account.name} is suspended`)
  }

  return (
    <li className="flex flex-wrap items-center gap-3 border-t py-3 first:border-t-0">
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2">
          <p className="font-medium break-words">{account.name}</p>
          <span className={cn('rounded-full px-2 py-0.5 text-[11px] font-semibold', STATUS_STYLE[account.status])}>
            {STATUS_LABEL[account.status]}
          </span>
          {account.is_demo && <span className="rounded-full bg-muted px-2 py-0.5 text-[11px] text-muted-foreground">Demo</span>}
        </div>
        <p className="truncate text-xs text-muted-foreground">
          {ROLE_LABELS[account.role]} · {account.email}
          {account.works_with.length > 0 && ` · works with ${account.works_with.join(', ')}`} · since {formatDate(account.created_at)}
        </p>
      </div>
      {account.can_suspend ? (
        <ConfirmDialog
          trigger={
            <Button size="sm" variant={suspended ? 'outline' : 'ghost'}>
              {suspended ? <Play /> : <Ban />}
              {suspended ? 'Reactivate' : 'Suspend'}
            </Button>
          }
          title={suspended ? `Reactivate ${account.name}?` : `Suspend ${account.name}?`}
          description={
            suspended
              ? 'They can sign in again straight away.'
              : 'They are signed out everywhere and can’t sign in until you reactivate them. Their properties, quotes and history stay as they are.'
          }
          confirmLabel={suspended ? 'Reactivate' : 'Suspend'}
          confirmVariant={suspended ? 'default' : 'destructive'}
          onConfirm={() => run().catch((err) => toast.error(errorMessage(err)))}
        />
      ) : (
        <span className="inline-flex items-center gap-1 text-xs text-muted-foreground" title={why}>
          <Lock className="size-3.5" />
          {why}
        </span>
      )}
    </li>
  )
}

/** The CTO's list of every account in the company (D-025). */
export function AccountsPage() {
  const { data, isPending, error, refetch } = useAccounts()
  const groups = [
    { title: 'Admins', roles: ['cto'] },
    { title: 'Property managers', roles: ['manager'] },
    { title: 'Landlords', roles: ['landlord'] },
    { title: 'Tradespeople', roles: ['trade'] },
  ]

  return (
    <AppShell>
      <PageHeader
        title="Accounts"
        description="Everyone in the company. Suspending someone signs them out everywhere until you reactivate them."
        actions={<AddManagerDialog disabled={!data?.can_manage} />}
      />
      {data && !data.can_manage && (
        <p className="mt-4 flex items-center gap-2 rounded-xl bg-brand-soft/60 px-3 py-2 text-xs text-muted-foreground">
          <ShieldCheck className="size-4 shrink-0 text-brand-strong" />
          This is the public demo CTO: you can look around, but suspending and adding accounts are switched off.
        </p>
      )}
      {isPending ? (
        <Skeleton className="mt-8 h-48 rounded-2xl" />
      ) : error || !data ? (
        <div className="mt-8">
          <ErrorState error={error} onRetry={() => refetch()} />
        </div>
      ) : (
        groups.map((g) => {
          const list = data.accounts.filter((a) => g.roles.includes(a.role))
          if (!list.length) return null
          return (
            <section key={g.title} className="mt-6 rounded-2xl border bg-card px-4 py-2 sm:px-5">
              <h2 className="pt-2 pb-1 font-semibold">
                {g.title} <span className="text-sm font-normal text-muted-foreground">{list.length}</span>
              </h2>
              <ul>
                {list.map((a) => (
                  <AccountItem key={a.id} account={a} canManage={data.can_manage} />
                ))}
              </ul>
            </section>
          )
        })
      )}
    </AppShell>
  )
}
