import { KeyRound, LinkIcon } from 'lucide-react'
import { useEffect, useState, type FormEvent } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { toast } from 'sonner'

import { Logo } from '@/components/brand/Logo'
import { FormField } from '@/components/common/FormField'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Skeleton } from '@/components/ui/skeleton'
import { post } from '@/lib/api'
import { useAuth } from '@/lib/auth'
import { errorMessage } from '@/lib/errors'
import { useInvite } from '@/lib/queries'
import { ROLE_LABELS, type TokenResponse } from '@/lib/types'

/** A new landlord or tradesperson opens their one-time link and sets a password. */
export function WelcomePage() {
  const token = useParams().token ?? ''
  const { data: invite, isPending, error } = useInvite(token)
  const { startSession } = useAuth()
  const navigate = useNavigate()
  const [password, setPassword] = useState('')
  const [again, setAgain] = useState('')
  const [busy, setBusy] = useState(false)
  const mismatch = again.length > 0 && again !== password

  // Keep the link out of search engines and other sites' referrer logs.
  useEffect(() => {
    const metas = [
      Object.assign(document.createElement('meta'), { name: 'robots', content: 'noindex, nofollow' }),
      Object.assign(document.createElement('meta'), { name: 'referrer', content: 'no-referrer' }),
    ]
    metas.forEach((m) => document.head.appendChild(m))
    return () => metas.forEach((m) => m.remove())
  }, [])

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (password !== again) return
    setBusy(true)
    try {
      const res = await post<TokenResponse>(`/public/invites/${token}`, { password })
      startSession(res)
      toast.success(`Welcome to PandaView, ${res.user.name.split(' ')[0]}`)
      navigate('/', { replace: true })
    } catch (err) {
      toast.error(errorMessage(err))
      setBusy(false)
    }
  }

  return (
    <div className="flex min-h-svh flex-col bg-background">
      <header className="bg-ink">
        <div className="mx-auto flex h-16 max-w-md items-center px-4">
          <Logo tone="light" />
        </div>
        <div className="h-0.5 bg-gradient-to-r from-brand via-brand/60 to-transparent" />
      </header>
      <main className="mx-auto w-full max-w-md flex-1 px-4 py-10">
        {isPending ? (
          <Skeleton className="h-64 rounded-2xl" />
        ) : error || !invite ? (
          <div className="flex flex-col items-center rounded-2xl border bg-card px-6 py-12 text-center">
            <LinkIcon className="size-8 text-muted-foreground" />
            <h1 className="mt-3 text-xl font-semibold">This link is no longer valid</h1>
            <p className="mt-1 text-sm text-muted-foreground">
              It may have been used already or expired. Ask the property manager who invited you for a new one.
            </p>
            <Button asChild variant="outline" className="mt-5">
              <Link to="/login">Go to sign in</Link>
            </Button>
          </div>
        ) : (
          <form onSubmit={submit} className="rounded-2xl border bg-card p-6">
            <span className="flex size-11 items-center justify-center rounded-xl bg-brand-soft text-brand-strong">
              <KeyRound className="size-5" />
            </span>
            <h1 className="mt-4 text-2xl font-bold">Welcome, {invite.name.split(' ')[0]}</h1>
            <p className="mt-1 text-sm text-muted-foreground">
              {invite.invited_by ?? 'A property manager'} added you to PandaView as a {ROLE_LABELS[invite.role].toLowerCase()}.
              Choose a password to finish.
            </p>
            <div className="mt-6 grid gap-4">
              <FormField id="welcome-email" label="Your email (you sign in with this)">
                <Input id="welcome-email" value={invite.email} readOnly autoComplete="username" />
              </FormField>
              <FormField id="welcome-password" label="Password" hint="At least 8 characters.">
                <Input
                  id="welcome-password"
                  type="password"
                  required
                  minLength={8}
                  maxLength={128}
                  autoComplete="new-password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
              </FormField>
              <FormField id="welcome-again" label="Password again" hint={mismatch ? 'The passwords don’t match yet.' : undefined}>
                <Input
                  id="welcome-again"
                  type="password"
                  required
                  minLength={8}
                  maxLength={128}
                  autoComplete="new-password"
                  value={again}
                  aria-invalid={mismatch}
                  onChange={(e) => setAgain(e.target.value)}
                />
              </FormField>
              <Button type="submit" size="lg" disabled={busy || password.length < 8 || password !== again}>
                Set password and sign in
              </Button>
            </div>
          </form>
        )}
      </main>
    </div>
  )
}
