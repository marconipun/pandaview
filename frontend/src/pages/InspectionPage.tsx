import { ArrowRight, Camera, ClipboardList, Lock, Plus, RotateCcw, Trash2 } from 'lucide-react'
import { useNavigate, useParams } from 'react-router-dom'
import { toast } from 'sonner'

import { ConfirmDialog } from '@/components/common/ConfirmDialog'
import { ErrorState } from '@/components/common/ErrorState'
import { PageHeader } from '@/components/common/PageHeader'
import { AnalysisPanel } from '@/components/inspections/AnalysisPanel'
import { EvidenceGrid } from '@/components/inspections/EvidenceGrid'
import { EvidenceUploader } from '@/components/inspections/EvidenceUploader'
import { FindingDialog } from '@/components/inspections/FindingDialog'
import { FindingsList } from '@/components/inspections/FindingsList'
import { InspectionStatusBadge } from '@/components/inspections/InspectionStatusBadge'
import { StatusStepper } from '@/components/inspections/StatusStepper'
import { AppShell } from '@/components/layout/AppShell'
import { ReportCard } from '@/components/reports/ReportCard'
import { RoomKindIcon } from '@/components/properties/RoomKindIcon'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { useAuth } from '@/lib/auth'
import { errorMessage } from '@/lib/errors'
import { formatDate, formatDuration } from '@/lib/format'
import { useDeleteInspection, useInspection, useUpdateInspectionStatus } from '@/lib/queries'
import { INSPECTION_TYPE_LABELS, NEXT_STATUSES, ROOM_KIND_LABELS, type InspectionStatus } from '@/lib/types'

const ACTION_LABELS: Partial<Record<InspectionStatus, string>> = {
  in_progress: 'Start inspecting',
  in_review: 'Send to review',
  completed: 'Mark completed',
}

export function InspectionPage() {
  const id = Number(useParams().id)
  const { user } = useAuth()
  const isManager = user?.role === 'manager'
  const { data: insp, isPending, error, refetch } = useInspection(id)
  const setStatus = useUpdateInspectionStatus(id)
  const remove = useDeleteInspection(id)
  const navigate = useNavigate()

  if (isPending) {
    return (
      <AppShell>
        <Skeleton className="h-10 w-72" />
        <Skeleton className="mt-8 h-64 rounded-2xl" />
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

  async function changeStatus(next: InspectionStatus) {
    try {
      await setStatus.mutateAsync(next)
      toast.success(`Inspection ${next === 'completed' ? 'completed' : 'updated'}`)
    } catch (err) {
      toast.error(errorMessage(err))
    }
  }

  const locked = insp.status === 'completed'
  const canEdit = isManager && !locked
  const running = insp.analysis?.status === 'queued' || insp.analysis?.status === 'processing'
  const photos = insp.media.filter((m) => m.kind === 'photo').length
  const frames = insp.media.filter((m) => m.kind === 'frame').length
  const videos = insp.media.filter((m) => m.kind === 'video')
  const videoSeconds = videos.reduce((s, v) => s + (v.duration_s ?? 0), 0)
  const summary = [
    photos && `${photos} photo${photos === 1 ? '' : 's'}`,
    videos.length && `${videos.length} video${videos.length === 1 ? '' : 's'} (${formatDuration(videoSeconds)})`,
    frames && `${frames} video frame${frames === 1 ? '' : 's'}`,
  ]
    .filter(Boolean)
    .join(' · ')
  const perRoom = (roomId: number) => insp.media.filter((m) => m.room_id === roomId).length
  const issuesIn = (roomId: number) => insp.findings.filter((f) => f.room_id === roomId).length

  const next = NEXT_STATUSES[insp.status]
  const forward = next.find((s) => s !== 'in_progress' || insp.status === 'draft')
  const back = insp.status === 'in_review' ? 'in_progress' : undefined

  return (
    <AppShell>
      <PageHeader
        back={{ to: `/properties/${insp.property.id}`, label: insp.property.name }}
        eyebrow={
          <span className="inline-flex items-center gap-2">
            {INSPECTION_TYPE_LABELS[insp.type]} inspection
            <InspectionStatusBadge status={insp.status} />
          </span>
        }
        title={insp.property.name}
        description={`${insp.property.address} · started ${formatDate(insp.created_at)}`}
        actions={
          isManager && (
            <>
              {back && (
                <Button variant="outline" disabled={setStatus.isPending} onClick={() => changeStatus(back)}>
                  <RotateCcw />
                  Back to in progress
                </Button>
              )}
              {forward && (
                <Button disabled={setStatus.isPending} onClick={() => changeStatus(forward)}>
                  {ACTION_LABELS[forward]}
                  <ArrowRight />
                </Button>
              )}
            </>
          )
        }
      />

      <div className="mt-8 rounded-2xl border bg-card p-5">
        <StatusStepper status={insp.status} />
      </div>

      {locked && <ReportCard inspectionId={insp.id} isManager={isManager} />}

      <section className="mt-6 overflow-clip rounded-2xl border bg-card">
        <div className="relative overflow-hidden bg-ink p-5 text-ink-foreground sm:p-6">
          <div className="pointer-events-none absolute -top-16 -right-16 size-56 rounded-full bg-brand/25 blur-3xl" />
          <div className="relative flex items-start gap-4">
            <span className="flex size-11 shrink-0 items-center justify-center rounded-2xl bg-brand text-brand-foreground">
              <Camera className="size-5" />
            </span>
            <div className="min-w-0">
              <h2 className="text-lg font-semibold text-white">Evidence</h2>
              <p className="text-sm text-white/60">
                {summary ? `${summary}.` : 'No photos or videos yet.'}{' '}
                {canEdit && 'Film a walkthrough or take photos; PandaView will sort them into rooms and draft findings.'}
              </p>
            </div>
          </div>
        </div>
        <div className="space-y-5 p-4 sm:p-5">
          <AnalysisPanel insp={insp} canRun={canEdit} />
          {insp.media.length > 0 && (
            <EvidenceGrid
              inspectionId={insp.id}
              media={insp.media}
              rooms={insp.rooms}
              editable={canEdit}
              running={running}
            />
          )}
          {canEdit && <EvidenceUploader inspectionId={insp.id} rooms={insp.rooms} limits={insp.limits} />}
          {locked && (
            <p className="flex items-center gap-2 text-sm text-muted-foreground">
              <Lock className="size-4" />
              This inspection is completed, so its evidence and findings are locked.
            </p>
          )}
          {!isManager && insp.media.length === 0 && (
            <p className="text-sm text-muted-foreground">The manager hasn’t uploaded anything yet.</p>
          )}
        </div>
      </section>

      {(canEdit || insp.findings.length > 0 || insp.analysis?.status === 'ready') && (
        <section className="mt-8">
          <div className="mb-3 flex items-center justify-between gap-3">
            <div>
              <h2 className="flex items-center gap-2 text-lg font-semibold">
                <ClipboardList className="size-5 text-brand-strong" />
                Findings
              </h2>
              <p className="text-sm text-muted-foreground">
                {insp.findings.length
                  ? `${insp.findings.length} finding${insp.findings.length === 1 ? '' : 's'}${canEdit ? ' · the landlord sees them once you mark the inspection completed' : locked && isManager ? ' · request trade quotes for any repair' : ''}`
                  : insp.analysis?.status === 'ready'
                    ? 'No issues found'
                    : 'Nothing yet. Analyse the evidence, or add a finding yourself.'}
              </p>
            </div>
            {canEdit && (
              <FindingDialog
                inspectionId={insp.id}
                rooms={insp.rooms}
                media={insp.media}
                trigger={
                  <Button variant="outline" className="shrink-0">
                    <Plus />
                    Add finding
                  </Button>
                }
              />
            )}
          </div>
          {insp.findings.length > 0 && (
            <FindingsList
              inspectionId={insp.id}
              findings={insp.findings}
              media={insp.media}
              rooms={insp.rooms}
              editable={canEdit}
              quotes={locked ? { isManager } : undefined}
            />
          )}
        </section>
      )}

      <section className="mt-8">
        <h2 className="mb-3 text-lg font-semibold">Rooms in this inspection</h2>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {insp.rooms.map((r) => (
            <div key={r.id} className="flex items-center gap-3 rounded-2xl border bg-card p-4">
              <span className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-brand-soft text-brand-strong">
                <RoomKindIcon kind={r.kind} className="size-5" />
              </span>
              <div className="min-w-0 flex-1">
                <p className="truncate font-medium">{r.name}</p>
                <p className="text-xs text-muted-foreground">{ROOM_KIND_LABELS[r.kind]}</p>
              </div>
              <span className="text-right text-xs text-muted-foreground">
                {perRoom(r.id) || 'No'} file{perRoom(r.id) === 1 ? '' : 's'}
                {issuesIn(r.id) > 0 && (
                  <span className="block font-medium text-foreground">
                    {issuesIn(r.id)} issue{issuesIn(r.id) === 1 ? '' : 's'}
                  </span>
                )}
              </span>
            </div>
          ))}
        </div>
      </section>

      {isManager && insp.status === 'draft' && (
        <div className="mt-10">
          <ConfirmDialog
            title="Delete this draft inspection?"
            description="Only drafts can be deleted. This can’t be undone."
            confirmLabel="Delete draft"
            trigger={
              <Button variant="ghost" className="text-destructive hover:bg-destructive/10 hover:text-destructive">
                <Trash2 />
                Delete draft
              </Button>
            }
            onConfirm={async () => {
              await remove.mutateAsync()
              toast.success('Draft deleted')
              navigate(`/properties/${insp.property.id}`)
            }}
          />
        </div>
      )}
    </AppShell>
  )
}
