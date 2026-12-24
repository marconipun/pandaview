import { ArrowRight, FileText } from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'
import { toast } from 'sonner'

import { Button } from '@/components/ui/button'
import { errorMessage } from '@/lib/errors'
import { useCreateReport, useInspectionReport } from '@/lib/queries'

/** On a completed inspection: create the report (manager) or open it. */
export function ReportCard({ inspectionId, isManager }: { inspectionId: number; isManager: boolean }) {
  const { data: report, isPending } = useInspectionReport(inspectionId)
  const create = useCreateReport(inspectionId)
  const navigate = useNavigate()
  if (isPending) return null

  async function make() {
    try {
      const r = await create.mutateAsync()
      toast.success('Report created')
      navigate(`/reports/${r.id}`)
    } catch (err) {
      toast.error(errorMessage(err))
    }
  }

  const activeLinks = report?.links?.filter((l) => l.status === 'active').length ?? 0
  const text = report
    ? [
        report.signatures.length
          ? `Acknowledged by ${report.signatures.map((s) => s.name).join(', ')}`
          : report.can_sign
            ? 'Waiting for your signature'
            : 'Not acknowledged yet',
        isManager ? `${activeLinks} active share link${activeLinks === 1 ? '' : 's'}` : null,
      ]
        .filter(Boolean)
        .join(' · ')
    : isManager
      ? 'Make a clean report you can print, save as PDF, and share with a private link for signing.'
      : 'The manager hasn’t created the report yet.'

  return (
    <section className="mt-6 flex flex-col gap-4 rounded-2xl bg-ink p-5 text-ink-foreground sm:flex-row sm:items-center sm:p-6">
      <span className="flex size-11 shrink-0 items-center justify-center rounded-xl bg-brand text-brand-foreground">
        <FileText className="size-5" />
      </span>
      <div className="min-w-0 flex-1">
        <h2 className="font-semibold">{report ? 'Inspection report' : 'Create the inspection report'}</h2>
        <p className="text-sm text-ink-foreground/75">{text}</p>
      </div>
      {report ? (
        <Button asChild className="h-10 px-4">
          <Link to={`/reports/${report.id}`}>
            Open report
            <ArrowRight />
          </Link>
        </Button>
      ) : (
        isManager && (
          <Button className="h-10 px-4" onClick={make} disabled={create.isPending}>
            {create.isPending ? 'Creating…' : 'Create report'}
            <ArrowRight />
          </Button>
        )
      )}
    </section>
  )
}
