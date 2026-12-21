import { Check } from 'lucide-react'
import { useState, type FormEvent, type ReactNode } from 'react'
import { toast } from 'sonner'

import { FormField } from '@/components/common/FormField'
import { Alert, AlertDescription } from '@/components/ui/alert'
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
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Textarea } from '@/components/ui/textarea'
import { errorMessage } from '@/lib/errors'
import { formatDuration } from '@/lib/format'
import { useSaveFinding } from '@/lib/queries'
import {
  SEVERITY_LABELS,
  WHOLE_PROPERTY,
  type Finding,
  type FindingInput,
  type Media,
  type Room,
  type Severity,
} from '@/lib/types'
import { cn } from '@/lib/utils'

const WHOLE = 'whole'
const EMPTY: FindingInput = {
  room_id: null,
  item: '',
  condition: '',
  severity: 'medium',
  recommended_action: '',
  evidence_media_id: null,
}

interface FindingDialogProps {
  trigger: ReactNode
  inspectionId: number
  rooms: Room[]
  media: Media[]
  /** The finding to edit; leave out to add a new one. */
  finding?: Finding
}

/** Add a finding by hand, or correct one the AI drafted. */
export function FindingDialog({ trigger, inspectionId, rooms, media, finding }: FindingDialogProps) {
  const [open, setOpen] = useState(false)
  const [values, setValues] = useState<FindingInput>(EMPTY)
  const [error, setError] = useState<string | null>(null)
  const save = useSaveFinding(inspectionId)
  const set = (change: Partial<FindingInput>) => setValues((v) => ({ ...v, ...change }))

  // Pictures of the chosen room first. A video is picked through its frames.
  const pictures = media
    .filter((m) => m.kind !== 'video')
    .sort((a, b) => Number(b.room_id === values.room_id) - Number(a.room_id === values.room_id))

  function handleOpenChange(next: boolean) {
    setOpen(next)
    if (!next) return
    setError(null)
    setValues(
      finding
        ? {
            room_id: finding.room_id,
            item: finding.item,
            condition: finding.condition,
            severity: finding.severity,
            recommended_action: finding.recommended_action,
            evidence_media_id: finding.evidence_media_id,
          }
        : EMPTY,
    )
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault()
    setError(null)
    try {
      await save.mutateAsync({ id: finding?.id, values })
      toast.success(finding ? 'Finding saved' : 'Finding added')
      setOpen(false)
    } catch (err) {
      setError(errorMessage(err))
    }
  }

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogTrigger asChild>{trigger}</DialogTrigger>
      <DialogContent className="max-h-[92svh] overflow-y-auto sm:max-w-lg">
        <form onSubmit={handleSubmit} className="flex min-w-0 flex-col gap-5">
          <DialogHeader>
            <DialogTitle className="font-heading text-xl">{finding ? 'Edit finding' : 'Add a finding'}</DialogTitle>
            <DialogDescription>
              {finding ? 'Correct anything the AI got wrong.' : 'Record something the AI missed.'}
            </DialogDescription>
          </DialogHeader>
          {error && (
            <Alert variant="destructive">
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          )}
          <div className="grid grid-cols-2 gap-4">
            <FormField id="finding-room" label="Room">
              <Select
                value={values.room_id === null ? WHOLE : String(values.room_id)}
                onValueChange={(v) => set({ room_id: v === WHOLE ? null : Number(v) })}
              >
                <SelectTrigger id="finding-room" className="w-full">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {rooms.map((r) => (
                    <SelectItem key={r.id} value={String(r.id)}>
                      {r.name}
                    </SelectItem>
                  ))}
                  <SelectItem value={WHOLE}>{WHOLE_PROPERTY}</SelectItem>
                </SelectContent>
              </Select>
            </FormField>
            <FormField id="finding-severity" label="Severity">
              <Select value={values.severity} onValueChange={(v) => set({ severity: v as Severity })}>
                <SelectTrigger id="finding-severity" className="w-full">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {(Object.keys(SEVERITY_LABELS) as Severity[]).map((s) => (
                    <SelectItem key={s} value={s}>
                      {SEVERITY_LABELS[s]}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </FormField>
          </div>
          <FormField id="finding-item" label="Item or area">
            <Input
              id="finding-item"
              required
              maxLength={120}
              placeholder="e.g. Kitchen tap"
              value={values.item}
              onChange={(e) => set({ item: e.target.value })}
            />
          </FormField>
          <FormField id="finding-condition" label="Condition">
            <Textarea
              id="finding-condition"
              required
              maxLength={500}
              rows={2}
              placeholder="What is wrong?"
              value={values.condition}
              onChange={(e) => set({ condition: e.target.value })}
            />
          </FormField>
          <FormField id="finding-action" label="Recommended action">
            <Textarea
              id="finding-action"
              required
              maxLength={500}
              rows={2}
              placeholder="What should be done?"
              value={values.recommended_action}
              onChange={(e) => set({ recommended_action: e.target.value })}
            />
          </FormField>
          {pictures.length > 0 && (
            <div className="flex min-w-0 flex-col gap-2">
              <Label>Evidence (optional)</Label>
              <div className="flex gap-2 overflow-x-auto p-1" role="group" aria-label="Evidence picture">
                {pictures.map((m) => {
                  const chosen = m.id === values.evidence_media_id
                  const room = rooms.find((r) => r.id === m.room_id)?.name
                  return (
                    <button
                      key={m.id}
                      type="button"
                      aria-pressed={chosen}
                      aria-label={`Use picture${room ? ` of ${room}` : ''}${m.timestamp_s != null ? `, video at ${formatDuration(m.timestamp_s)}` : ''}`}
                      onClick={() => set({ evidence_media_id: chosen ? null : m.id })}
                      className={cn(
                        'relative h-16 w-20 shrink-0 overflow-hidden rounded-lg bg-muted outline-none focus-visible:ring-3 focus-visible:ring-ring/50',
                        chosen && 'ring-3 ring-brand',
                      )}
                    >
                      <img src={m.thumb_url} alt="" loading="lazy" className="size-full object-cover" />
                      {m.timestamp_s != null && (
                        <span className="absolute right-1 bottom-1 rounded bg-black/65 px-1 text-[10px] text-white tabular-nums">
                          {formatDuration(m.timestamp_s)}
                        </span>
                      )}
                      {chosen && (
                        <span className="absolute top-1 left-1 flex size-5 items-center justify-center rounded-full bg-brand text-brand-foreground">
                          <Check className="size-3.5" />
                        </span>
                      )}
                    </button>
                  )
                })}
              </div>
            </div>
          )}
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => setOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={save.isPending}>
              {save.isPending ? 'Saving…' : finding ? 'Save changes' : 'Add finding'}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
