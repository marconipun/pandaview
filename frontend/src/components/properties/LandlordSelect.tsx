import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { useLandlords } from '@/lib/queries'

const NONE = 'none'

interface LandlordSelectProps {
  id?: string
  value: number | null
  onChange: (id: number | null) => void
}

export function LandlordSelect({ id, value, onChange }: LandlordSelectProps) {
  const { data: landlords = [] } = useLandlords()
  return (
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
  )
}
