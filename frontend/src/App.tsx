import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'

import { RequireAuth } from '@/components/layout/RequireAuth'
import { Toaster } from '@/components/ui/sonner'
import { ApiError } from '@/lib/api'
import { AuthProvider, useAuth } from '@/lib/auth'
import { DashboardPage } from '@/pages/DashboardPage'
import { InspectionPage } from '@/pages/InspectionPage'
import { LandingPage } from '@/pages/LandingPage'
import { LoginPage } from '@/pages/LoginPage'
import { AccountsPage } from '@/pages/AccountsPage'
import { PeoplePage } from '@/pages/PeoplePage'
import { PropertiesPage } from '@/pages/PropertiesPage'
import { PropertyPage } from '@/pages/PropertyPage'
import { PublicReportPage } from '@/pages/PublicReportPage'
import { QuoteRequestPage } from '@/pages/QuoteRequestPage'
import { QuotesPage } from '@/pages/QuotesPage'
import { ReportPage } from '@/pages/ReportPage'
import { WelcomePage } from '@/pages/WelcomePage'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      // Don't retry "not found" / "not allowed"; retry once for network hiccups.
      retry: (count, err) => !(err instanceof ApiError && err.status >= 400 && err.status < 500) && count < 1,
    },
  },
})

/** "/" is the marketing page for visitors and the dashboard for signed-in users. */
function HomeRoute() {
  const { user, loading } = useAuth()
  if (loading) return <p className="p-6 text-sm text-muted-foreground">Loading…</p>
  return user ? <DashboardPage /> : <LandingPage />
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/" element={<HomeRoute />} />
            <Route
              path="/properties"
              element={
                <RequireAuth roles={['manager', 'landlord', 'cto']}>
                  <PropertiesPage />
                </RequireAuth>
              }
            />
            <Route
              path="/properties/:id"
              element={
                <RequireAuth roles={['manager', 'landlord', 'cto']}>
                  <PropertyPage />
                </RequireAuth>
              }
            />
            <Route
              path="/inspections/:id"
              element={
                <RequireAuth roles={['manager', 'landlord', 'cto']}>
                  <InspectionPage />
                </RequireAuth>
              }
            />
            <Route
              path="/reports/:id"
              element={
                <RequireAuth roles={['manager', 'landlord', 'cto']}>
                  <ReportPage />
                </RequireAuth>
              }
            />
            <Route
              path="/quotes"
              element={
                <RequireAuth>
                  <QuotesPage />
                </RequireAuth>
              }
            />
            <Route
              path="/quotes/:id"
              element={
                <RequireAuth>
                  <QuoteRequestPage />
                </RequireAuth>
              }
            />
            <Route
              path="/people"
              element={
                <RequireAuth roles={['manager']}>
                  <PeoplePage />
                </RequireAuth>
              }
            />
            <Route
              path="/accounts"
              element={
                <RequireAuth roles={['cto']}>
                  <AccountsPage />
                </RequireAuth>
              }
            />
            {/* One-time link for a new landlord or tradesperson to set a password. */}
            <Route path="/welcome/:token" element={<WelcomePage />} />
            {/* Shared report: read-only, no sign-in. */}
            <Route path="/r/:token" element={<PublicReportPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
        <Toaster position="top-center" richColors={false} />
      </AuthProvider>
    </QueryClientProvider>
  )
}
