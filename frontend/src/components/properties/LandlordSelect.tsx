import { Link } from 'react-router-dom'

import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { useLandlords } from '@/lib/queries'

const NONE = 'none'

interface LandlordSelectProps {
  id?: string
  value: number | null
  onChange: (id: number | null) => void
}

/** The manager's own landlords (People page). */
export function LandlordSelect({ id, value, onChange }: LandlordSelectProps) {
  const { data: landlords = [], isPending } = useLandlords()
  return (
    <>
      <Select value={value ? String(value) : NONE} onValueChange={(v) => onChange(v === NONE ? null : Number(v))}>
        <SelectTrigger id={id} className="w-full">
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value={NONE}>No landlord linked</SelectItem>
          {landlords.map((l) => (
            <SelectItem key={l.id} value={String(l.id)}>
              {l.name} · {l.email}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
      {!isPending && landlords.length === 0 && (
        <p className="text-xs text-muted-foreground">
          No landlords yet.{' '}
          <Link to="/people" className="font-medium text-brand-strong underline-offset-4 hover:underline">
            Add one on the People page
          </Link>
          .
        </p>
      )}
    </>
  )
}
