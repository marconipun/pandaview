import { HardHat, KeyRound, UserPlus, Users } from 'lucide-react'

import { EmptyState } from '@/components/common/EmptyState'
import { ErrorState } from '@/components/common/ErrorState'
import { PageHeader } from '@/components/common/PageHeader'
import { AppShell } from '@/components/layout/AppShell'
import { PersonCard } from '@/components/people/PersonCard'
import { PersonFormDialog } from '@/components/people/PersonFormDialog'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { usePeople } from '@/lib/queries'
import type { PersonRow } from '@/lib/types'

function Group({ title, icon: Icon, people, empty }: { title: string; icon: typeof Users; people: PersonRow[]; empty: string }) {
  return (
    <section className="mt-8">
      <h2 className="flex items-center gap-2 text-lg font-semibold">
        <Icon className="size-4 text-brand-strong" />
        {title}
        <span className="text-sm font-normal text-muted-foreground">{people.length}</span>
      </h2>
      {people.length ? (
        <ul className="mt-3 grid gap-3 lg:grid-cols-2">
          {people.map((p) => (
            <PersonCard key={p.id} person={p} />
          ))}
        </ul>
      ) : (
        <p className="mt-3 rounded-2xl border border-dashed px-4 py-6 text-center text-sm text-muted-foreground">{empty}</p>
      )}
    </section>
  )
}

/** The manager's own landlords and tradespeople (D-015, D-023). */
export function PeoplePage() {
  const { data = [], isPending, error, refetch } = usePeople()
  const landlords = data.filter((p) => p.role === 'landlord')
  const trades = data.filter((p) => p.role === 'trade')
  const addButton = (
    <PersonFormDialog
      trigger={
        <Button size="lg">
          <UserPlus />
          Add person
        </Button>
      }
    />
  )

  return (
    <AppShell>
      <PageHeader
        title="People"
        description="The landlords and tradespeople you work with. Only you see this list."
        actions={addButton}
      />
      {isPending ? (
        <Skeleton className="mt-8 h-28 rounded-2xl" />
      ) : error ? (
        <div className="mt-8">
          <ErrorState error={error} onRetry={() => refetch()} />
        </div>
      ) : data.length === 0 ? (
        <div className="mt-8">
          <EmptyState
            icon={Users}
            title="No people yet"
            description="Add your landlords and tradespeople. Each gets a one-time link to set their own password."
            action={addButton}
          />
        </div>
      ) : (
        <>
          <Group title="Landlords" icon={KeyRound} people={landlords} empty="No landlords yet. Add one to link them to a property." />
          <Group title="Tradespeople" icon={HardHat} people={trades} empty="No tradespeople yet. Add some to request quotes." />
        </>
      )}
    </AppShell>
  )
}
