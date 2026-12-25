/**
 * Server data hooks (React Query). Pages call these instead of fetching directly,
 * so loading, caching and refreshing after a change work the same everywhere.
 */
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { ApiError, api, del, patch, post, put } from '@/lib/api'
import type {
  Account,
  Accounts,
  AnalysisJob,
  CompanyInsights,
  ManagerCreated,
  DashboardStats,
  Finding,
  FindingInput,
  Inspection,
  InspectionDetail,
  InspectionStatus,
  InspectionType,
  Media,
  InviteInfo,
  InviteLink,
  Person,
  PersonCreated,
  PersonInput,
  PersonRow,
  Photo,
  PropertyDetail,
  PropertyListItem,
  QuoteInput,
  QuoteMessage,
  QuoteRequest,
  QuoteRequestListItem,
  Report,
  ReportListItem,
  Room,
  RoomKind,
  ShareLink,
  ShareLinkCreated,
  SignInput,
  Trade,
  TradeJob,
} from '@/lib/types'

export const keys = {
  stats: ['dashboard-stats'] as const,
  properties: ['properties'] as const,
  property: (id: number) => ['properties', id] as const,
  inspection: (id: number) => ['inspections', id] as const,
  landlords: ['landlords'] as const,
  reports: ['reports'] as const,
  report: (id: number) => ['reports', id] as const,
  inspectionReport: (inspectionId: number) => ['reports', 'inspection', inspectionId] as const,
  publicReport: (token: string) => ['public-report', token] as const,
  trades: ['trades'] as const,
  quoteRequests: ['quote-requests'] as const,
  quoteRequest: (id: number) => ['quote-requests', id] as const,
  people: ['people'] as const,
  insights: ['admin', 'insights'] as const,
  accounts: ['admin', 'accounts'] as const,
  invite: (token: string) => ['invite', token] as const,
}

// ---------- Reads ----------
export const useDashboardStats = (enabled = true) =>
  useQuery({ queryKey: keys.stats, queryFn: () => api<DashboardStats>('/dashboard/stats'), enabled })

export const useProperties = (enabled = true) =>
  useQuery({ queryKey: keys.properties, queryFn: () => api<PropertyListItem[]>('/properties'), enabled })

export const useProperty = (id: number) =>
  useQuery({ queryKey: keys.property(id), queryFn: () => api<PropertyDetail>(`/properties/${id}`) })

export const useInspection = (id: number) =>
  useQuery({
    queryKey: keys.inspection(id),
    queryFn: () => api<InspectionDetail>(`/inspections/${id}`),
    // While an analysis runs, check its progress every 1.5 s.
    refetchInterval: (q) => {
      const status = q.state.data?.analysis?.status
      return status === 'queued' || status === 'processing' ? 1500 : false
    },
  })

export const useLandlords = (enabled = true) =>
  useQuery({ queryKey: keys.landlords, queryFn: () => api<Person[]>('/landlords'), enabled })

// ---------- Changes ----------
/** After any change, refresh properties, inspections and dashboard counts. */
function useRefresh() {
  const qc = useQueryClient()
  return () => {
    qc.invalidateQueries({ queryKey: keys.properties })
    qc.invalidateQueries({ queryKey: ['inspections'] })
    qc.invalidateQueries({ queryKey: keys.stats })
  }
}

export interface NewProperty {
  name: string
  address: string
  landlord_id: number | null
  /** Omit for the starter rooms. */
  rooms?: { name: string; kind: RoomKind }[]
}

export function useCreateProperty() {
  const onSuccess = useRefresh()
  return useMutation({ mutationFn: (body: NewProperty) => post<PropertyDetail>('/properties', body), onSuccess })
}

export interface PropertyChanges {
  name?: string
  address?: string
  landlord_id?: number | null
  clear_landlord?: boolean
}

export function useUpdateProperty(id: number) {
  const onSuccess = useRefresh()
  return useMutation({ mutationFn: (body: PropertyChanges) => patch<PropertyDetail>(`/properties/${id}`, body), onSuccess })
}

export function useDeleteProperty(id: number) {
  const onSuccess = useRefresh()
  return useMutation({ mutationFn: () => del(`/properties/${id}`), onSuccess })
}

export function useAddRoom(propertyId: number) {
  const onSuccess = useRefresh()
  return useMutation({
    mutationFn: (body: { name: string; kind: RoomKind }) => post<Room>(`/properties/${propertyId}/rooms`, body),
    onSuccess,
  })
}

export function useUpdateRoom() {
  const onSuccess = useRefresh()
  return useMutation({
    mutationFn: ({ id, ...body }: { id: number; name?: string; kind?: RoomKind }) => patch<Room>(`/rooms/${id}`, body),
    onSuccess,
  })
}

export function useDeleteRoom() {
  const onSuccess = useRefresh()
  return useMutation({ mutationFn: (id: number) => del(`/rooms/${id}`), onSuccess })
}

export function useReorderRooms(propertyId: number) {
  const qc = useQueryClient()
  const refresh = useRefresh()
  return useMutation({
    mutationFn: (roomIds: number[]) => put<Room[]>(`/properties/${propertyId}/rooms/order`, { room_ids: roomIds }),
    // Move the rooms on screen straight away; the server confirms.
    onMutate: (roomIds) => {
      qc.setQueryData<PropertyDetail>(keys.property(propertyId), (old) =>
        old ? { ...old, rooms: roomIds.map((id) => old.rooms.find((r) => r.id === id)!).filter(Boolean) } : old,
      )
    },
    onSettled: refresh,
  })
}

export function useStartInspection(propertyId: number) {
  const onSuccess = useRefresh()
  return useMutation({
    mutationFn: (type: InspectionType) => post<Inspection>(`/properties/${propertyId}/inspections`, { type }),
    onSuccess,
  })
}

export function useUpdateInspectionStatus(id: number) {
  const onSuccess = useRefresh()
  return useMutation({
    mutationFn: (status: InspectionStatus) => patch<InspectionDetail>(`/inspections/${id}`, { status }),
    onSuccess,
  })
}

export function useDeleteInspection(id: number) {
  const onSuccess = useRefresh()
  return useMutation({ mutationFn: () => del(`/inspections/${id}`), onSuccess })
}

// ---------- Analysis ----------
export function useStartAnalysis(inspectionId: number) {
  const onSuccess = useRefresh()
  return useMutation({ mutationFn: () => post<AnalysisJob>(`/inspections/${inspectionId}/analysis`, {}), onSuccess })
}

// ---------- Inspection evidence ----------
export function useInvalidateInspection(id: number) {
  const qc = useQueryClient()
  return () => qc.invalidateQueries({ queryKey: keys.inspection(id) })
}

export function useSetMediaRoom() {
  const onSuccess = useRefresh()
  return useMutation({
    mutationFn: ({ mediaId, roomId }: { mediaId: number; roomId: number | null }) =>
      patch<Media>(`/inspection-media/${mediaId}`, { room_id: roomId }),
    onSuccess,
  })
}

/** Move several pictures to a room (null = whole property), or confirm the rooms they are in. */
export function useAssignRooms(inspectionId: number) {
  const onSuccess = useRefresh()
  return useMutation({
    mutationFn: (body: { media_ids: number[]; room_id?: number | null; confirm?: boolean }) =>
      post<void>(`/inspections/${inspectionId}/media/rooms`, body),
    onSuccess,
  })
}

export function useDeleteMedia() {
  const onSuccess = useRefresh()
  return useMutation({ mutationFn: (mediaId: number) => del(`/inspection-media/${mediaId}`), onSuccess })
}

// ---------- Findings ----------
/** Add a finding, or save changes to an existing one when it has an id. */
export function useSaveFinding(inspectionId: number) {
  const onSuccess = useRefresh()
  return useMutation({
    mutationFn: ({ id, values }: { id?: number; values: FindingInput }) =>
      id ? put<Finding>(`/findings/${id}`, values) : post<Finding>(`/inspections/${inspectionId}/findings`, values),
    onSuccess,
  })
}

export function useDeleteFinding() {
  const onSuccess = useRefresh()
  return useMutation({ mutationFn: (id: number) => del(`/findings/${id}`), onSuccess })
}

// ---------- Photos ----------
export function uploadPhotos(propertyId: number, files: File[], roomId?: number | null) {
  const form = new FormData()
  files.forEach((f) => form.append('files', f))
  if (roomId != null) form.append('room_id', String(roomId))
  return api<Photo[]>(`/properties/${propertyId}/photos`, { method: 'POST', body: form })
}

export function useUploadPhotos(propertyId: number) {
  const onSuccess = useRefresh()
  return useMutation({
    mutationFn: ({ files, roomId }: { files: File[]; roomId?: number | null }) => uploadPhotos(propertyId, files, roomId),
    onSuccess,
  })
}

export function useSetCoverPhoto() {
  const onSuccess = useRefresh()
  return useMutation({ mutationFn: (photoId: number) => post<Photo>(`/photos/${photoId}/cover`, {}), onSuccess })
}

export function useDeletePhoto() {
  const onSuccess = useRefresh()
  return useMutation({ mutationFn: (photoId: number) => del(`/photos/${photoId}`), onSuccess })
}

// ---------- Reports (M7) ----------
export const useReports = (enabled = true) =>
  useQuery({ queryKey: keys.reports, queryFn: () => api<ReportListItem[]>('/reports'), enabled })

export const useReport = (id: number) => useQuery({ queryKey: keys.report(id), queryFn: () => api<Report>(`/reports/${id}`) })

/** The inspection's report, or null if none has been made yet. */
export const useInspectionReport = (inspectionId: number, enabled = true) =>
  useQuery({
    queryKey: keys.inspectionReport(inspectionId),
    queryFn: async () => {
      try {
        return await api<Report>(`/inspections/${inspectionId}/report`)
      } catch (err) {
        if (err instanceof ApiError && err.status === 404) return null
        throw err
      }
    },
    enabled,
  })

function useRefreshReports() {
  const qc = useQueryClient()
  return () => {
    qc.invalidateQueries({ queryKey: keys.reports })
    qc.invalidateQueries({ queryKey: keys.stats })
  }
}

export function useCreateReport(inspectionId: number) {
  const onSuccess = useRefreshReports()
  return useMutation({ mutationFn: () => post<Report>(`/inspections/${inspectionId}/report`, {}), onSuccess })
}

export function useCreateShareLink(reportId: number) {
  const onSuccess = useRefreshReports()
  return useMutation({
    mutationFn: (body: { label?: string; days: 7 | 30 | 90 }) => post<ShareLinkCreated>(`/reports/${reportId}/links`, body),
    onSuccess,
  })
}

export function useRevokeShareLink() {
  const onSuccess = useRefreshReports()
  return useMutation({ mutationFn: (linkId: number) => post<ShareLink>(`/share-links/${linkId}/revoke`, {}), onSuccess })
}

export function useSignReport(reportId: number) {
  const onSuccess = useRefreshReports()
  return useMutation({ mutationFn: (body: SignInput) => post<Report>(`/reports/${reportId}/sign`, body), onSuccess })
}

/** Public, read-only report behind a share link (no sign-in). */
export const usePublicReport = (token: string) =>
  useQuery({ queryKey: keys.publicReport(token), queryFn: () => api<Report>(`/public/reports/${token}`), staleTime: Infinity })

export function useSignPublicReport(token: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (body: SignInput) => post<Report>(`/public/reports/${token}/sign`, body),
    onSuccess: (report) => qc.setQueryData(keys.publicReport(token), report),
  })
}

// ---------- Trade quotes (M8) ----------
export const useTrades = (enabled = true) =>
  useQuery({ queryKey: keys.trades, queryFn: () => api<Trade[]>('/trades'), enabled })

export const useQuoteRequests = (enabled = true) =>
  useQuery({ queryKey: keys.quoteRequests, queryFn: () => api<QuoteRequestListItem[]>('/quote-requests'), enabled })

/** The manager and landlord get the full request; a tradesperson gets their own view of the job. */
export const useQuoteRequest = <T extends QuoteRequest | TradeJob>(id: number) =>
  useQuery({ queryKey: keys.quoteRequest(id), queryFn: () => api<T>(`/quote-requests/${id}`) })

function useRefreshQuotes() {
  const qc = useQueryClient()
  return () => {
    qc.invalidateQueries({ queryKey: keys.quoteRequests })
    qc.invalidateQueries({ queryKey: ['inspections'] })
    qc.invalidateQueries({ queryKey: keys.stats })
  }
}

export function useRequestQuotes(findingId: number) {
  const onSuccess = useRefreshQuotes()
  return useMutation({
    mutationFn: (body: { trade_ids: number[]; note?: string | null; needed_by?: string | null }) =>
      post<QuoteRequest>(`/findings/${findingId}/quote-request`, body),
    onSuccess,
  })
}

export function useSendQuote(requestId: number) {
  const onSuccess = useRefreshQuotes()
  return useMutation({
    mutationFn: (body: QuoteInput) => put<TradeJob>(`/quote-requests/${requestId}/my-quote`, body),
    onSuccess,
  })
}

export function useWithdrawQuote(requestId: number) {
  const onSuccess = useRefreshQuotes()
  return useMutation({
    mutationFn: () => post<TradeJob>(`/quote-requests/${requestId}/my-quote/withdraw`, {}),
    onSuccess,
  })
}

export function useRecommendQuote() {
  const onSuccess = useRefreshQuotes()
  return useMutation({ mutationFn: (quoteId: number) => post<QuoteRequest>(`/quotes/${quoteId}/recommend`, {}), onSuccess })
}

export function useAcceptQuote() {
  const onSuccess = useRefreshQuotes()
  return useMutation({ mutationFn: (quoteId: number) => post<QuoteRequest>(`/quotes/${quoteId}/accept`, {}), onSuccess })
}

export function useResolveFinding() {
  const onSuccess = useRefreshQuotes()
  return useMutation({ mutationFn: (findingId: number) => post<Finding>(`/findings/${findingId}/resolve`, {}), onSuccess })
}

export function useSendQuoteMessage(requestId: number) {
  const onSuccess = useRefreshQuotes()
  return useMutation({
    mutationFn: (body: { body: string; trade_id?: number }) =>
      post<QuoteMessage[]>(`/quote-requests/${requestId}/messages`, body),
    onSuccess,
  })
}

// ---------- People (M6b) ----------
export const usePeople = () => useQuery({ queryKey: keys.people, queryFn: () => api<PersonRow[]>('/people') })

/** People changes also change who can be picked as a landlord or for quotes. */
function useRefreshPeople() {
  const qc = useQueryClient()
  return () => {
    qc.invalidateQueries({ queryKey: keys.people })
    qc.invalidateQueries({ queryKey: keys.landlords })
    qc.invalidateQueries({ queryKey: keys.trades })
  }
}

export function useAddPerson() {
  const onSuccess = useRefreshPeople()
  return useMutation({ mutationFn: (body: PersonInput) => post<PersonCreated>('/people', body), onSuccess })
}

export function useUpdatePerson() {
  const onSuccess = useRefreshPeople()
  return useMutation({
    mutationFn: ({ id, ...body }: Partial<PersonInput> & { id: number }) => patch<PersonRow>(`/people/${id}`, body),
    onSuccess,
  })
}

export function useNewInviteLink() {
  return useMutation({ mutationFn: (id: number) => post<InviteLink>(`/people/${id}/invite`, {}) })
}

export function usePausePerson() {
  const onSuccess = useRefreshPeople()
  return useMutation({
    mutationFn: ({ id, pause }: { id: number; pause: boolean }) =>
      post<PersonRow>(`/people/${id}/${pause ? 'pause' : 'resume'}`, {}),
    onSuccess,
  })
}

export function useRemovePerson() {
  const onSuccess = useRefreshPeople()
  return useMutation({ mutationFn: (id: number) => del(`/people/${id}`), onSuccess })
}

export const useInvite = (token: string) =>
  useQuery({ queryKey: keys.invite(token), queryFn: () => api<InviteInfo>(`/public/invites/${token}`) })

// ---------- CTO (D-025) ----------
export const useInsights = () =>
  useQuery({ queryKey: keys.insights, queryFn: () => api<CompanyInsights>('/admin/insights') })

export const useAccounts = () => useQuery({ queryKey: keys.accounts, queryFn: () => api<Accounts>('/admin/accounts') })

export function useSuspendAccount() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, suspend }: { id: number; suspend: boolean }) =>
      post<Account>(`/admin/accounts/${id}/${suspend ? 'suspend' : 'reactivate'}`, {}),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['admin'] }),
  })
}

export function useAddManager() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (body: { name: string; email: string; phone?: string | null }) =>
      post<ManagerCreated>('/admin/managers', body),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['admin'] }),
  })
}
