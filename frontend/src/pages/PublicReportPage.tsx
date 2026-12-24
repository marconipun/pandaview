import { CheckCircle2, LinkIcon, Printer } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'

import { Logo } from '@/components/brand/Logo'
import { ReportDocument } from '@/components/reports/ReportDocument'
import { SignForm } from '@/components/reports/SignForm'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { ApiError } from '@/lib/api'
import { usePublicReport, useSignPublicReport } from '@/lib/queries'

/** Keep this page out of search engines and don't pass the link on to other sites. */
function usePrivatePage() {
  useEffect(() => {
    const metas = [
      Object.assign(document.createElement('meta'), { name: 'robots', content: 'noindex, nofollow' }),
      Object.assign(document.createElement('meta'), { name: 'referrer', content: 'no-referrer' }),
    ]
    metas.forEach((m) => document.head.appendChild(m))
    return () => metas.forEach((m) => m.remove())
  }, [])
}

function Frame({ children, onPrint }: { children: React.ReactNode; onPrint?: () => void }) {
  return (
    <div className="min-h-svh bg-background">
      <header className="bg-ink print:hidden">
        <div className="mx-auto flex h-16 max-w-4xl items-center justify-between gap-3 px-4 sm:px-6">
          <Logo tone="light" />
          {onPrint && (
            <Button variant="secondary" size="lg" onClick={onPrint}>
              <Printer />
              <span className="hidden sm:inline">Print / Save as PDF</span>
              <span className="sm:hidden">PDF</span>
            </Button>
          )}
        </div>
        <div className="h-0.5 bg-gradient-to-r from-brand via-brand/60 to-transparent" />
      </header>
      <main className="mx-auto max-w-4xl px-4 py-8 sm:px-6 print:max-w-none print:p-0">{children}</main>
    </div>
  )
}

/** A report opened through a share link: read-only, no sign-in. */
export function PublicReportPage() {
  const token = useParams().token ?? ''
  const { data: report, isPending, error } = usePublicReport(token)
  const sign = useSignPublicReport(token)
  const signedKey = `pandaview.signed.${token.slice(0, 12)}`
  const [signedHere, setSignedHere] = useState(() => localStorage.getItem(signedKey) === '1')
  usePrivatePage()

  useEffect(() => {
    if (report) document.title = `Inspection report: ${report.property_name}`
    return () => {
      document.title = 'PandaView'
    }
  }, [report])

  if (isPending) {
    return (
      <Frame>
        <Skeleton className="h-96 rounded-2xl" />
      </Frame>
    )
  }
  if (error) {
    const gone = error instanceof ApiError && error.status === 404
    return (
      <Frame>
        <div className="mx-auto max-w-md rounded-2xl border bg-card px-6 py-12 text-center">
          <span className="mx-auto flex size-12 items-center justify-center rounded-2xl bg-muted">
            <LinkIcon className="size-6 text-muted-foreground" />
          </span>
          <h1 className="mt-4 text-xl font-semibold">{gone ? 'This link is no longer available' : 'Something went wrong'}</h1>
          <p className="mt-2 text-sm text-muted-foreground">
            {gone
              ? 'It may have expired or been switched off. Ask the person who sent it for a new link.'
              : 'Please try again in a moment. The server may be waking up.'}
          </p>
        </div>
      </Frame>
    )
  }

  return (
    <Frame onPrint={() => window.print()}>
      <p className="mb-4 rounded-xl bg-brand-soft px-4 py-3 text-sm print:hidden">
        This inspection report was shared with you. It is read-only. Please read it, then acknowledge it at the bottom.
      </p>
      <ReportDocument report={report} />
      <div className="mt-8">
        {signedHere ? (
          <p className="flex items-center gap-2 rounded-2xl border bg-card p-5 font-medium print:hidden">
            <CheckCircle2 className="size-5 text-brand-strong" />
            Thank you. Your acknowledgement is on the report.
          </p>
        ) : (
          <SignForm
            onSign={async (body) => {
              await sign.mutateAsync(body)
              localStorage.setItem(signedKey, '1')
              setSignedHere(true)
            }}
          />
        )}
      </div>
    </Frame>
  )
}
