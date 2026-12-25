export type Role = 'manager' | 'landlord' | 'trade' | 'cto'

export interface User {
  id: number
  email: string
  name: string
  role: Role
  phone: string | null
  trade_type: string | null
}

export interface TokenResponse {
  access_token: string
  token_type: string
  user: User
}

export interface DemoAccount {
  role: Role
  email: string
  name: string
}

export const ROLE_LABELS: Record<Role, string> = {
  manager: 'Property manager',
  landlord: 'Landlord',
  trade: 'Tradesperson',
  cto: 'CTO',
}

// ---------- Properties, rooms, inspections ----------
export type RoomKind =
  | 'kitchen'
  | 'living'
  | 'bedroom'
  | 'bathroom'
  | 'hallway'
  | 'dining'
  | 'utility'
  | 'exterior'
  | 'other'

export type InspectionType = 'check_in' | 'check_out' | 'mid_term' | 'general'
export type InspectionStatus = 'draft' | 'in_progress' | 'in_review' | 'completed'

export interface Person {
  id: number
  name: string
  email: string
}

export interface Room {
  id: number
  property_id: number
  name: string
  kind: RoomKind
  sort_order: number
}

export interface Photo {
  id: number
  room_id: number | null
  width: number
  height: number
  is_cover: boolean
  created_at: string
  /** Short-lived signed links. */
  url: string
  thumb_url: string
}

export type MediaKind = 'photo' | 'video' | 'frame'

/** Evidence captured during an inspection. */
export interface Media {
  id: number
  kind: MediaKind
  room_id: number | null
  width: number | null
  height: number | null
  duration_s: number | null
  size_bytes: number
  content_type: string
  original_name: string | null
  created_at: string
  /** Short-lived signed links: the photo or video, and a thumbnail / poster frame. */
  url: string
  thumb_url: string
  /** Who set the room: the AI (with a confidence score) or the manager. */
  room_source: 'ai' | 'human' | null
  room_confidence: number | null
  /** Frames: the video they were taken from, and when. */
  parent_video_id: number | null
  timestamp_s: number | null
  analysed: boolean
}

export type JobStatus = 'queued' | 'processing' | 'ready' | 'failed'

export interface AnalysisJob {
  id: number
  status: JobStatus
  step: string | null
  progress: number
  provider: string
  error: string | null
  attempts: number
  summary: string | null
  created_at: string
  finished_at: string | null
}

export type Severity = 'low' | 'medium' | 'high' | 'urgent'

export const SEVERITY_LABELS: Record<Severity, string> = {
  urgent: 'Urgent',
  high: 'High',
  medium: 'Medium',
  low: 'Low',
}

export interface Finding {
  id: number
  room_id: number | null
  item: string
  condition: string
  severity: Severity
  recommended_action: string
  source: 'ai' | 'manual'
  /** A manager changed it after it was created. */
  edited: boolean
  status: 'open' | 'quote_requested' | 'quote_accepted' | 'resolved'
  confidence: number | null
  evidence_media_id: number | null
  evidence_timestamp_s: number | null
  created_at: string
  updated_at: string
  /** The finding's quote request, on completed inspections (M8). */
  quote_request_id?: number | null
}

/** What the manager fills in when adding or editing a finding. */
export type FindingInput = Pick<
  Finding,
  'room_id' | 'item' | 'condition' | 'severity' | 'recommended_action' | 'evidence_media_id'
>

/** Below this the AI's room is highlighted for the manager to check. */
export const LOW_CONFIDENCE = 0.6
/** The AI wasn't sure of this picture's room and nobody has checked it yet. */
export const needsCheck = (m: Media) =>
  m.kind !== 'video' && m.room_source === 'ai' && (m.room_confidence ?? 0) < LOW_CONFIDENCE
/** Label for evidence that shows the property in general, not one room. */
export const WHOLE_PROPERTY = 'Whole property'

export interface UploadLimits {
  max_photo_mb: number
  max_video_mb: number
  max_video_seconds: number
}

export interface Inspection {
  id: number
  property_id: number
  type: InspectionType
  status: InspectionStatus
  created_at: string
  updated_at: string
}

export interface PropertySummary {
  id: number
  name: string
  address: string
}

export interface PropertyListItem extends PropertySummary {
  room_count: number
  photo_count: number
  cover: Photo | null
  landlord: Person | null
  latest_inspection: Inspection | null
  open_inspections: number
}

export interface PropertyDetail extends PropertySummary {
  manager: Person
  landlord: Person | null
  rooms: Room[]
  photos: Photo[]
  cover: Photo | null
  inspections: Inspection[]
  created_at: string
}

export interface InspectionDetail extends Inspection {
  property: PropertySummary
  rooms: Room[]
  media: Media[]
  limits: UploadLimits
  analysis: AnalysisJob | null
  findings: Finding[]
  unanalysed: number
}

export interface DashboardStats {
  properties: number
  open_inspections: number
  findings_to_review: number
  quotes_waiting: number
  reports_to_sign: number
  quote_requests: number
  quotes_sent: number
}

export const ROOM_KIND_LABELS: Record<RoomKind, string> = {
  hallway: 'Hallway',
  living: 'Living room',
  kitchen: 'Kitchen',
  dining: 'Dining room',
  bedroom: 'Bedroom',
  bathroom: 'Bathroom',
  utility: 'Utility',
  exterior: 'Exterior / garden',
  other: 'Other',
}

export const INSPECTION_TYPE_LABELS: Record<InspectionType, string> = {
  check_in: 'Check-in',
  check_out: 'Check-out',
  mid_term: 'Mid-term',
  general: 'General',
}

export const INSPECTION_STATUS_LABELS: Record<InspectionStatus, string> = {
  draft: 'Draft',
  in_progress: 'In progress',
  in_review: 'In review',
  completed: 'Completed',
}

/** Allowed next statuses; mirrors TRANSITIONS in backend/app/routers/inspections.py. */
export const NEXT_STATUSES: Record<InspectionStatus, InspectionStatus[]> = {
  draft: ['in_progress'],
  in_progress: ['in_review'],
  in_review: ['in_progress', 'completed'],
  completed: [],
}

// ---------- Reports (M7) ----------
export interface ReportEvidence {
  kind: MediaKind
  timestamp_s: number | null
  url: string
  thumb_url: string
}

export interface ReportFinding {
  item: string
  condition: string
  severity: Severity
  recommended_action: string
  source: 'ai' | 'manual'
  edited: boolean
  evidence: ReportEvidence | null
}

export interface ReportRoom {
  /** null = the whole property */
  id: number | null
  name: string
  kind: RoomKind | null
  findings: ReportFinding[]
  photos: ReportEvidence[]
}

export interface ReportSignature {
  name: string
  signed_at: string
  via: 'link' | 'app'
  image_url: string | null
}

export type ShareLinkStatus = 'active' | 'expired' | 'revoked'

export interface ShareLink {
  id: number
  label: string | null
  created_at: string
  expires_at: string
  revoked_at: string | null
  last_opened_at: string | null
  open_count: number
  status: ShareLinkStatus
  signatures: number
}

/** Returned once, when the link is made: only a hash of the token is kept. */
export interface ShareLinkCreated extends ShareLink {
  token: string
}

export interface Report {
  id: number
  inspection_id: number
  created_at: string
  property_name: string
  address: string
  inspection_type: InspectionType
  started_at: string
  completed_at: string
  manager_name: string | null
  landlord_name: string | null
  severity_counts: Record<Severity, number>
  rooms: ReportRoom[]
  signatures: ReportSignature[]
  /** Only for the manager who owns the property. */
  links: ShareLink[] | null
  can_sign: boolean
}

export interface ReportListItem {
  id: number
  inspection_id: number
  property_id: number
  property_name: string
  inspection_type: InspectionType
  created_at: string
  signed_by_me: boolean
  signatures: number
}

export interface SignInput {
  name: string
  accepted: true
  signature_png?: string | null
}

// ---------- Trade quotes (M8) ----------
export type FindingStatus = Finding['status']

export const FINDING_STATUS_LABELS: Record<FindingStatus, string> = {
  open: 'Open',
  quote_requested: 'Quote requested',
  quote_accepted: 'Quote accepted',
  resolved: 'Resolved',
}

export const TRADE_TYPE_LABELS: Record<string, string> = {
  plumbing: 'Plumbing',
  electrical: 'Electrical',
  gas: 'Gas and heating',
  carpentry: 'Carpentry',
  roofing: 'Roofing',
  decorating: 'Painting and decorating',
  cleaning: 'Cleaning',
  general: 'General maintenance',
}

export interface Trade {
  id: number
  name: string
  trade_type: string | null
  phone: string | null
  email: string | null
}

export type QuoteStatus = 'submitted' | 'withdrawn' | 'accepted' | 'declined'

export interface Quote {
  id: number
  trade_id: number
  amount_pence: number
  days: number
  earliest_start: string | null
  message: string | null
  status: QuoteStatus
  recommended: boolean
  created_at: string
  updated_at: string
}

export interface QuoteMessage {
  id: number
  sender_name: string
  from_trade: boolean
  body: string
  created_at: string
}

export interface JobFinding {
  id: number
  item: string
  condition: string
  severity: Severity
  recommended_action: string
  room_name: string
  evidence: ReportEvidence | null
}

export interface QuoteInvite {
  trade: Trade
  quote: Quote | null
  messages: QuoteMessage[]
}

/** A quote request as the manager or landlord sees it. */
export interface QuoteRequest {
  id: number
  status: 'open' | 'accepted'
  property_id: number
  property_name: string
  inspection_id: number
  finding: JobFinding
  note: string | null
  needed_by: string | null
  created_at: string
  accepted_by_name: string | null
  accepted_at: string | null
  invites: QuoteInvite[]
  can_manage: boolean
  can_accept: boolean
  finding_status: FindingStatus
}

/** A quote request as an invited tradesperson sees it. */
export interface TradeJob {
  id: number
  status: 'open' | 'accepted'
  property_name: string
  /** Shown once their quote is accepted. */
  address: string | null
  finding: JobFinding
  note: string | null
  needed_by: string | null
  created_at: string
  manager: Trade
  quote: Quote | null
  messages: QuoteMessage[]
  outcome: 'waiting' | 'accepted' | 'declined'
}

export interface QuoteRequestListItem {
  id: number
  status: 'open' | 'accepted'
  property_name: string
  item: string
  severity: Severity
  room_name: string
  created_at: string
  quotes: number
  lowest_pence: number | null
  needs_you: boolean
  label: string
}

export interface QuoteInput {
  amount_pence: number
  days: number
  earliest_start?: string | null
  message?: string | null
}

export const tradeLabel = (t: Pick<Trade, 'trade_type'>) =>
  t.trade_type ? (TRADE_TYPE_LABELS[t.trade_type] ?? t.trade_type) : 'Tradesperson'


// ---------- People (M6b) ----------
export type PersonStatus = 'invited' | 'active' | 'paused'

export interface PersonRow {
  id: number
  name: string
  email: string
  role: 'landlord' | 'trade'
  phone: string | null
  trade_type: string | null
  /** The manager's own private note. */
  note: string | null
  status: PersonStatus
  added_by_me: boolean
  /** Name, email, phone and trade: only for people I added who haven't set a password yet. */
  can_edit: boolean
  /** My properties this landlord is linked to. */
  properties: string[]
  added_at: string
}

export interface PersonInput {
  role: 'landlord' | 'trade'
  name: string
  email: string
  phone?: string | null
  trade_type?: string | null
  note?: string | null
}

export interface InviteLink {
  invite_token: string
  invite_expires_at: string
}

export interface PersonCreated {
  person: PersonRow
  invite_token: string | null
  invite_expires_at: string | null
  existing_account: boolean
}

export interface InviteInfo {
  name: string
  email: string
  role: Role
  invited_by: string | null
}

export const PERSON_STATUS_LABELS: Record<PersonStatus, string> = {
  invited: 'Invited',
  active: 'Active',
  paused: 'Paused',
}

// ---------- CTO (D-025) ----------
export interface CountRow {
  label: string
  count: number
}

export interface CompanyInsights {
  /** The public demo CTO: demo company only, account changes disabled. */
  demo: boolean
  properties: number
  inspections_by_status: CountRow[]
  reports: number
  reports_signed: number
  findings_by_severity: CountRow[]
  findings_by_status: CountRow[]
  top_issues: CountRow[]
  quote_requests_open: number
  quote_requests_accepted: number
  average_quote_pence: number | null
  accepted_value_pence: number
  average_days_to_accept: number | null
  people: { role: 'manager' | 'landlord' | 'trade'; active: number; invited: number; suspended: number }[]
  ai_jobs: CountRow[]
  pictures_analysed: number
  ai_jobs_failed: number
  months: { month: string; inspections: number; findings: number }[]
  managers: {
    id: number
    name: string
    properties: number
    inspections_this_month: number
    findings_to_review: number
    quotes_waiting: number
  }[]
}

export type AccountStatus = 'active' | 'invited' | 'suspended'

export interface Account {
  id: number
  name: string
  email: string
  role: Role
  status: AccountStatus
  works_with: string[]
  created_at: string
  is_demo: boolean
  can_suspend: boolean
}

export interface Accounts {
  can_manage: boolean
  accounts: Account[]
}

export interface ManagerCreated {
  account: Account
  invite_token: string
  invite_expires_at: string
}
