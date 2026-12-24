import { PenLine } from 'lucide-react'
import { useRef, useState, type FormEvent } from 'react'
import { toast } from 'sonner'

import { FormField } from '@/components/common/FormField'
import { SignaturePad, type SignaturePadHandle } from '@/components/reports/SignaturePad'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { errorMessage } from '@/lib/errors'
import type { SignInput } from '@/lib/types'

interface SignFormProps {
  defaultName?: string
  onSign: (body: SignInput) => Promise<unknown>
}

/** "I have read this report": tick, type your name, optionally draw a signature. */
export function SignForm({ defaultName = '', onSign }: SignFormProps) {
  const [name, setName] = useState(defaultName)
  const [accepted, setAccepted] = useState(false)
  const [busy, setBusy] = useState(false)
  const pad = useRef<SignaturePadHandle>(null)
  const ready = accepted && name.trim().length >= 2

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (!ready) return
    setBusy(true)
    try {
      await onSign({ name: name.trim(), accepted: true, signature_png: pad.current?.toPng() ?? null })
      toast.success('Thank you. Your acknowledgement is recorded.')
    } catch (err) {
      toast.error(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <form onSubmit={submit} className="rounded-2xl border bg-card p-5 sm:p-6 print:hidden">
      <h2 className="flex items-center gap-2 text-lg font-semibold">
        <PenLine className="size-5 text-brand-strong" />
        Acknowledge this report
      </h2>
      <p className="mt-1 text-sm text-muted-foreground">
        Confirm you have read it. Your name, signature and the time are added to the report.
      </p>
      <div className="mt-5 grid gap-5">
        <label className="-my-2 flex cursor-pointer items-start gap-3 py-2 text-sm">
          <input
            type="checkbox"
            checked={accepted}
            onChange={(e) => setAccepted(e.target.checked)}
            className="mt-0.5 size-5 shrink-0 accent-[var(--brand-strong)]"
          />
          I have read this inspection report.
        </label>
        <FormField id="sign-name" label="Your full name">
          <Input id="sign-name" value={name} onChange={(e) => setName(e.target.value)} autoComplete="name" maxLength={120} required />
        </FormField>
        <SignaturePad ref={pad} />
        <Button type="submit" size="lg" disabled={!ready || busy} className="h-11 sm:w-fit sm:px-5">
          {busy ? 'Saving…' : 'Sign and acknowledge'}
        </Button>
      </div>
    </form>
  )
}
