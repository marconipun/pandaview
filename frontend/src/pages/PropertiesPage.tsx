import { useQueryClient } from '@tanstack/react-query'
import { Building2, Plus } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { toast } from 'sonner'

import { EmptyState } from '@/components/common/EmptyState'
import { ErrorState } from '@/components/common/ErrorState'
import { PageHeader } from '@/components/common/PageHeader'
import { AppShell } from '@/components/layout/AppShell'
import { PropertyCard } from '@/components/properties/PropertyCard'
import { PropertyFormDialog } from '@/components/properties/PropertyFormDialog'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { useAuth } from '@/lib/auth'
import { errorMessage } from '@/lib/errors'
import { uploadPhotos, useCreateProperty, useProperties } from '@/lib/queries'

export function PropertiesPage() {
  const { user } = useAuth()
  const isManager = user?.role === 'manager'
  const { data: properties, isPending, error, refetch } = useProperties()
  const create = useCreateProperty()
  const queryClient = useQueryClient()
  const navigate = useNavigate()

  const addButton = isManager && (
    <PropertyFormDialog
      title="Add a property"
      description="You can edit rooms after saving."
      submitLabel="Add property"
      footnote="We'll add starter rooms (hallway, living room, kitchen, bathroom, bedroom). Rename or remove them any time."
      withPhotos
      trigger={
        <Button size="lg">
          <Plus />
          Add property
        </Button>
      }
      onSubmit={async (values, photos) => {
        const created = await create.mutateAsync(values)
        if (photos.length) {
          try {
            await uploadPhotos(created.id, photos)
          } catch (err) {
            // The property exists; photos can be added again from its page.
            toast.error(`Property saved, but photos failed: ${errorMessage(err)}`)
          }
          queryClient.invalidateQueries({ queryKey: ['properties'] })
        }
        toast.success(`${created.name} added`)
        navigate(`/properties/${created.id}`)
      }}
    />
  )

  return (
    <AppShell>
      <PageHeader
        title="Properties"
        description={isManager ? 'Everything you manage, in one place.' : 'Properties linked to your account.'}
        actions={addButton}
      />
      <div className="mt-8">
        {isPending ? (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {[0, 1, 2].map((i) => (
              <Skeleton key={i} className="h-48 rounded-2xl" />
            ))}
          </div>
        ) : error ? (
          <ErrorState error={error} onRetry={() => refetch()} />
        ) : properties.length === 0 ? (
          <EmptyState
            icon={Building2}
            title="No properties yet"
            description={
              isManager
                ? 'Add your first property to start inspecting it.'
                : 'When a manager links you to a property, it will appear here.'
            }
            action={addButton}
          />
        ) : (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {properties.map((p) => (
              <PropertyCard key={p.id} property={p} />
            ))}
          </div>
        )}
      </div>
    </AppShell>
  )
}
