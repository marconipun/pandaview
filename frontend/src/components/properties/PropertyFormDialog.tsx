import { useState, type FormEvent, type ReactNode } from 'react'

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
import { PendingPhotos } from '@/components/photos/PendingPhotos'
import { PhotoDropzone } from '@/components/photos/PhotoDropzone'
import { errorMessage } from '@/lib/errors'

import { LandlordSelect } from './LandlordSelect'

export interface PropertyFormValues {
  name: string
  address: string
  landlord_id: number | null
}

interface PropertyFormDialogProps {
  trigger: ReactNode
  title: string
  description?: string
  submitLabel: string
  initial?: PropertyFormValues
  /** Extra note under the form, e.g. about starter rooms. */
  footnote?: string
  /** Show a photo picker; chosen files are passed to onSubmit. */
  withPhotos?: boolean
  onSubmit: (values: PropertyFormValues, photos: File[]) => Promise<unknown>
}

const EMPTY: PropertyFormValues = { name: '', address: '', landlord_id: null }

/** Add or edit a property. */
export function PropertyFormDialog({
  trigger,
  title,
  description,
  submitLabel,
  initial = EMPTY,
  footnote,
  withPhotos = false,
  onSubmit,
}: PropertyFormDialogProps) {
  const [open, setOpen] = useState(false)
  const [values, setValues] = useState(initial)
  const [photos, setPhotos] = useState<File[]>([])
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  function handleOpenChange(next: boolean) {
    setOpen(next)
    if (next) {
      setValues(initial)
      setPhotos([])
      setError(null)
    }
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      await onSubmit({ ...values, name: values.name.trim(), address: values.address.trim() }, photos)
      setOpen(false)
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogTrigger asChild>{trigger}</DialogTrigger>
      <DialogContent className="max-h-[92svh] overflow-y-auto sm:max-w-md">
        <form onSubmit={handleSubmit} className="flex flex-col gap-5">
          <DialogHeader>
            <DialogTitle className="font-heading text-xl">{title}</DialogTitle>
            {description && <DialogDescription>{description}</DialogDescription>}
          </DialogHeader>
          {error && (
            <Alert variant="destructive">
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          )}
          <FormField id="property-name" label="Name">
            <Input
              id="property-name"
              required
              maxLength={120}
              placeholder="e.g. Flat 4, Riverside Court"
              value={values.name}
              onChange={(e) => setValues({ ...values, name: e.target.value })}
            />
          </FormField>
          <FormField id="property-address" label="Address">
            <Input
              id="property-address"
              required
              maxLength={300}
              placeholder="Street, town, postcode"
              value={values.address}
              onChange={(e) => setValues({ ...values, address: e.target.value })}
            />
          </FormField>
          <FormField id="property-landlord" label="Landlord" hint="The landlord can view this property and sign its reports.">
            <LandlordSelect
              id="property-landlord"
              value={values.landlord_id}
              onChange={(landlord_id) => setValues({ ...values, landlord_id })}
            />
          </FormField>
          {withPhotos && (
            <div className="flex flex-col gap-2">
              <Label>Photos (optional)</Label>
              <PendingPhotos files={photos} onRemove={(i) => setPhotos(photos.filter((_, j) => j !== i))} />
              <PhotoDropzone
                compact
                label={photos.length ? 'Add more photos' : 'Add photos of the property'}
                onFiles={(files) => setPhotos([...photos, ...files])}
              />
              <p className="text-xs text-muted-foreground">The first photo becomes the cover. Add room photos on the next page.</p>
            </div>
          )}
          {footnote && <p className="rounded-lg bg-brand-soft px-3 py-2 text-xs text-accent-foreground">{footnote}</p>}
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => setOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={busy}>
              {busy ? 'Saving…' : submitLabel}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
