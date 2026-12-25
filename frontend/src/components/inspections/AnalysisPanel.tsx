import { AlertTriangle, CheckCircle2, Eye, Loader2, RotateCw, Sparkles } from 'lucide-react'
import { toast } from 'sonner'

import { Button } from '@/components/ui/button'
import { useAuth } from '@/lib/auth'
import { errorMessage } from '@/lib/errors'
import { useStartAnalysis } from '@/lib/queries'
import type { InspectionDetail } from '@/lib/types'
import { cn } from '@/lib/utils'

const STEPS = ['Extracting video frames', 'Sorting into rooms', 'Drafting findings']

interface AnalysisPanelProps {
  insp: InspectionDetail
  canRun: boolean
}

/** Start the analysis and follow it: queued → processing (with steps) → ready, or failed with a retry. */
export function AnalysisPanel({ insp, canRun }: AnalysisPanelProps) {
  const start = useStartAnalysis(insp.id)
  const { user } = useAuth()
  const job = insp.analysis
  const running = job?.status === 'queued' || job?.status === 'processing'
  const hasEvidence = insp.media.some((m) => m.kind !== 'frame')

  async function run() {
    try {
      await start.mutateAsync()
      toast.success('Analysis started')
    } catch (err) {
      toast.error(errorMessage(err))
    }
  }

  if (!job && !hasEvidence) return null

  // CTOs see the result read-only (no Analyse button: canRun is false). Landlords never see AI drafts: the manager checks them first (D-017). Say so instead of "Ready to analyse".
  if (user?.role === 'landlord') {
    if (insp.status === 'completed') return null
    return (
      <div className="flex items-start gap-3 rounded-2xl border bg-brand-soft/40 p-4">
        <span className="flex size-9 shrink-0 items-center justify-center rounded-xl bg-ink text-brand">
          <Eye className="size-4" />
        </span>
        <div className="min-w-0">
          <p className="text-sm font-semibold">
            {insp.status === 'in_review' ? 'Your property manager is checking the results' : 'Inspection under way'}
          </p>
          <p className="text-xs text-muted-foreground">
            The photos are sorted into rooms and checked for issues by your property manager. You’ll see the rooms,
            findings and report here once the inspection is completed.
          </p>
        </div>
      </div>
    )
  }

  const runButton = canRun && !running && (
    <Button size="sm" onClick={run} disabled={start.isPending || (job?.status === 'ready' && insp.unanalysed === 0)}>
      {job?.status === 'failed' ? <RotateCw /> : <Sparkles />}
      {job?.status === 'failed' ? 'Retry analysis' : job ? 'Analyse new files' : 'Analyse evidence'}
    </Button>
  )

  return (
    <div
      className={cn(
        'rounded-2xl border p-4',
        job?.status === 'failed' ? 'border-destructive/30 bg-destructive/5' : 'bg-brand-soft/40',
      )}
      aria-live="polite"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex min-w-0 items-start gap-3">
          <span
            className={cn(
              'flex size-9 shrink-0 items-center justify-center rounded-xl',
              job?.status === 'failed' ? 'bg-destructive/10 text-destructive' : 'bg-ink text-brand',
            )}
          >
            {running ? (
              <Loader2 className="size-4 animate-spin" />
            ) : job?.status === 'failed' ? (
              <AlertTriangle className="size-4" />
            ) : job?.status === 'ready' ? (
              <CheckCircle2 className="size-4" />
            ) : (
              <Sparkles className="size-4" />
            )}
          </span>
          <div className="min-w-0">
            <p className="text-sm font-semibold">
              {!job && 'Ready to analyse'}
              {job?.status === 'queued' && 'Queued…'}
              {job?.status === 'processing' && (job.step ?? 'Processing…')}
              {job?.status === 'ready' && 'Analysis ready'}
              {job?.status === 'failed' && 'Analysis failed'}
            </p>
            <p className="text-xs text-muted-foreground">
              {!job && 'PandaView will sort the photos and video frames into rooms and draft findings for you to review.'}
              {running && 'You can leave this page; it carries on in the background.'}
              {job?.status === 'ready' &&
                `${job.summary}.${insp.unanalysed ? ` ${insp.unanalysed} new file${insp.unanalysed === 1 ? '' : 's'} not analysed yet.` : ''}`}
              {job?.status === 'failed' && (job.error ?? 'Something went wrong.')}
            </p>
          </div>
        </div>
        {runButton}
      </div>
      {running && (
        <div className="mt-3 space-y-2">
          <div className="h-1.5 overflow-hidden rounded-full bg-muted" role="progressbar" aria-valuenow={job.progress}>
            <div className="h-full rounded-full bg-brand transition-[width] duration-500" style={{ width: `${job.progress}%` }} />
          </div>
          <ol className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground">
            {STEPS.map((s, i) => {
              const current = STEPS.indexOf(job.step ?? '')
              return (
                <li key={s} className={cn(i < current && 'text-brand-strong', i === current && 'font-medium text-foreground')}>
                  {i < current ? '✓ ' : `${i + 1}. `}
                  {s}
                </li>
              )
            })}
          </ol>
        </div>
      )}
    </div>
  )
}
