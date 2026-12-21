import { useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'

import { BrandPanel } from '@/components/auth/BrandPanel'
import { DEMO_PASSWORD, DemoAccountButtons } from '@/components/auth/DemoAccountButtons'
import { LoginForm } from '@/components/auth/LoginForm'
import { Logo } from '@/components/brand/Logo'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { useAuth } from '@/lib/auth'

export function LoginPage() {
  const { user, login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [demoError, setDemoError] = useState<string | null>(null)

  const from = (location.state as { from?: string } | null)?.from ?? '/'
  if (user) return <Navigate to={from} replace />

  async function handleLogin(e: string, p: string) {
    await login(e, p)
    navigate(from, { replace: true })
  }

  return (
    <div className="grid min-h-svh lg:grid-cols-[1.1fr_1fr]">
      <BrandPanel />
      <main className="flex items-center justify-center bg-background px-5 py-10">
        <div className="w-full max-w-md">
          <Link to="/" aria-label="PandaView home" className="mb-10 inline-block rounded-lg lg:hidden">
            <Logo />
          </Link>
          <h1 className="text-3xl font-bold">Welcome back</h1>
          <p className="mt-2 mb-8 text-muted-foreground">Sign in to manage your property inspections.</p>
          <div className="flex flex-col gap-8">
            <LoginForm
              email={email}
              password={password}
              onEmailChange={setEmail}
              onPasswordChange={setPassword}
              onSubmit={handleLogin}
            />
            {demoError && (
              <Alert variant="destructive">
                <AlertDescription>{demoError}</AlertDescription>
              </Alert>
            )}
            <DemoAccountButtons
              selectedEmail={email}
              onPick={async (a) => {
                // One click: fill the form and sign straight in.
                setEmail(a.email)
                setPassword(DEMO_PASSWORD)
                setDemoError(null)
                try {
                  await handleLogin(a.email, DEMO_PASSWORD)
                } catch (err) {
                  setDemoError(err instanceof Error ? err.message : 'Sign-in failed')
                }
              }}
            />
          </div>
        </div>
      </main>
    </div>
  )
}
