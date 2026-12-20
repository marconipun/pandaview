export function formatDate(iso: string): string {
  // The API sends UTC timestamps; SQLite may drop the zone, so treat bare values as UTC.
  const d = new Date(/[zZ]|[+-]\d\d:?\d\d$/.test(iso) ? iso : `${iso}Z`)
  return d.toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' })
}
