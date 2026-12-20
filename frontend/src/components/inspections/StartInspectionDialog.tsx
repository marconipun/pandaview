import { ClipboardCheck, LogIn, LogOut, Repeat, type LucideIcon } from 'lucide-react'
import { useState, type ReactNode } from 'react'
import { useNavigate } from 'react-router-dom'
import { toast } from 'sonner'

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
import { errorMessage } from '@/lib/errors'
import { useStartInspection } from '@/lib/queries'
import { INSPECTION_TYPE_LABELS, type InspectionType } from '@/lib/types'
import { cn } from '@/lib/utils'

const OPTIONS: { type: InspectionType; icon: LucideIcon; text: string }[] = [
  { type: 'check_in', icon: LogIn, text: 'Record the condition when a tenancy starts.' },
  { type: 'check_out', icon: LogOut, text: 'Compare against check-in when a tenancy ends.' },
  { type: 'mid_term', icon: Repeat, text: 'A routine visit during the tenancy.' },
  { type: 'general', icon: ClipboardCheck, text: 'Any other walkthrough or survey.' },
]

export function StartInspectionDialog({ propertyId, trigger }: { propertyId: number; trigger: ReactNode }) {
  const [open, setOpen] = useState(false)
  const [type, setType] = useState<InspectionType>('check_in')
  const start = useStartInspection(propertyId)
  const navigate = useNavigate()

  async function handleStart() {
    try {
      const insp = await start.mutateAsync(type)
      setOpen(false)
      toast.success(`${INSPECTION_TYPE_LABELS[type]} inspection started`)
      navigate(`/inspections/${insp.id}`)
    } catch (err) {
      toast.error(errorMessage(err))
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>{trigger}</DialogTrigger>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle className="font-heading text-xl">Start an inspection</DialogTitle>
          <DialogDescription>Choose the type. You can upload photos and video next.</DialogDescription>
        </DialogHeader>
        <div role="radiogroup" aria-label="Inspection type" className="grid gap-2">
          {OPTIONS.map(({ type: t, icon: Icon, text }) => (
            <button
              key={t}
              type="button"
              role="radio"
              aria-checked={type === t}
              onClick={() => setType(t)}
              className={cn(
                'flex items-center gap-3 rounded-xl border p-3 text-left transition-all outline-none hover:border-brand/50 focus-visible:ring-3 focus-visible:ring-ring/40',
                type === t && 'border-brand bg-brand-soft',
              )}
            >
              <span
                className={cn(
                  'flex size-9 shrink-0 items-center justify-center rounded-lg',
                  type === t ? 'bg-brand text-brand-foreground' : 'bg-ink text-brand',
                )}
              >
                <Icon className="size-4" />
              </span>
              <span>
                <span className="block text-sm font-medium">{INSPECTION_TYPE_LABELS[t]}</span>
                <span className="block text-xs text-muted-foreground">{text}</span>
              </span>
            </button>
          ))}
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={() => setOpen(false)}>
            Cancel
          </Button>
          <Button onClick={handleStart} disabled={start.isPending}>
            {start.isPending ? 'Starting…' : 'Start inspection'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
