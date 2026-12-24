import { Printer } from 'lucide-react'
import { useParams } from 'react-router-dom'

import { ErrorState } from '@/components/common/ErrorState'
import { PageHeader } from '@/components/common/PageHeader'
import { AppShell } from '@/components/layout/AppShell'
import { ReportDocument } from '@/components/reports/ReportDocument'
import { SharePanel } from '@/components/reports/SharePanel'
import { SignForm } from '@/components/reports/SignForm'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { useAuth } from '@/lib/auth'
import { useReport, useSignReport } from '@/lib/queries'
import { INSPECTION_TYPE_LABELS } from '@/lib/types'

/** A report inside the app: the manager shares it, the landlord reads and signs it. */
export function ReportPage() {
  const id = Number(useParams().id)
  const { user } = useAuth()
  const { data: report, isPending, error, refetch } = useReport(id)
  const sign = useSignReport(id)

  if (isPending) {
    return (
      <AppShell>
        <Skeleton className="h-10 w-72" />
        <Skeleton className="mt-8 h-96 rounded-2xl" />
      </AppShell>
    )
  }
  if (error) {
    return (
      <AppShell>
        <ErrorState error={error} onRetry={() => refetch()} />
      </AppShell>
    )
  }

  return (
    <AppShell>
      <div className="print:hidden">
        <PageHeader
          back={{ to: `/inspections/${report.inspection_id}`, label: 'Back to the inspection' }}
          eyebrow={`${INSPECTION_TYPE_LABELS[report.inspection_type]} inspection`}
          title="Inspection report"
          description={report.property_name}
          actions={
            <Button variant="outline" onClick={() => window.print()}>
              <Printer />
              Print / Save as PDF
            </Button>
          }
        />
      </div>
      {report.links && (
        <div className="mt-8">
          <SharePanel report={report} />
        </div>
      )}
      <div className="mt-8 print:mt-0">
        <ReportDocument report={report} />
      </div>
      {report.can_sign && (
        <div className="mt-8">
          <SignForm defaultName={user?.name} onSign={(body) => sign.mutateAsync(body).then(() => refetch())} />
        </div>
      )}
    </AppShell>
  )
}
