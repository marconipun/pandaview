# PandaView MVP — Plan

> Living document. The final version of this file is the one-page plan sent with the submission.

## Goal
One reliable, end-to-end inspection journey: a property manager films or photographs a property,
the system allocates evidence to rooms and drafts findings, a human reviews everything, and the
result becomes a shareable, signable report and trade-quote requests.

## Stack and why
| Layer | Choice | Why |
|---|---|---|
| Frontend | React + TypeScript (Vite), Tailwind CSS | Typed, fast to build, mobile-first styling |
| Backend | FastAPI (Python 3.12), SQLAlchemy 2, Alembic, Pydantic | Light enough for free hosting; Python-first AI/video tooling; validation built in |
| Database | PostgreSQL (Supabase free tier) | Relational data model with real constraints |
| File storage | Supabase Storage, private bucket, signed URLs | Media never public; browser uploads directly via short-lived signed URL |
| Auth | Own JWT auth in FastAPI, bcrypt password hashes | All permissions enforced in one place, in the backend |
| AI | `AnalysisProvider` interface: Mock (default) → Gemini Flash (free) → Groq (fallback) | Swap the model without touching the rest of the app |
| Video | ffmpeg (via `imageio-ffmpeg`) extracts a frame every ~2–3 s, keeping timestamps | Frames become evidence with video timestamps |
| Jobs | `analysis_jobs` table + background worker: queued → processing → ready / failed | Visible processing state, retryable failures |
| Hosting | Frontend: Vercel · Backend: Render · DB/Storage: Supabase | All free tiers |
| Tests / CI | pytest, Vitest, GitHub Actions | Tests on every push |

## Roles and permissions (manager-centric)
| Role | Can |
|---|---|
| Property manager | Manage their own landlords and tradespeople (create/invite, edit, link to properties; D-015), create properties/rooms, run inspections, upload media, correct allocations, edit findings, generate and share/revoke reports, raise quote requests, compare and accept quotes |
| Landlord / viewer | Read properties they are linked to, their inspections and reports; acknowledge/sign reports; see quotes for their properties and accept one (D-013) |
| Tradesperson | See only quote requests sent to them; submit/update their own quote |

Every API route checks role **and** ownership (e.g. manager must own the property) in the backend.

## User journey
1. Sign in (demo login per role).
2. Manager creates a property (with rooms) and starts an inspection: check-in, check-out, mid-term or general.
3. Upload a walkthrough video and/or room photos from phone or computer.
4. Processing job runs: frames extracted, each photo/frame allocated to a room with a confidence score. User can reassign.
5. Analysis drafts room-by-room findings: room, item/area, condition, severity, recommended action, evidence (photo or video timestamp).
6. User reviews: edit, add manual, delete. Nothing is shared automatically; the landlord sees AI results only after the
   manager completes the inspection (D-017).
7. Generate report → print/PDF and a secure read-only share link. Recipient acknowledges/signs; owner can revoke.
8. Turn a finding into a quote request → ≥2 tradespeople quote → manager compares, contacts and may mark one "Recommended" →
   the manager **or the linked landlord** accepts one (first wins; who accepted and when is recorded; other quotes are declined)
   → finding status updates. With no landlord linked, only the manager can accept (D-013).

## Data model (draft)
```
users            id, email, password_hash, name, role(manager|landlord|trade), phone, trade_type
properties       id, manager_id→users, landlord_id→users?, name, address
rooms            id, property_id, name, kind(kitchen|bathroom|bedroom|...), sort_order
inspections      id, property_id, type(check_in|check_out|mid_term|general), status, created_by, created_at
media            id, inspection_id, kind(photo|video|frame), storage_path, parent_video_id?, timestamp_s?, upload_status,
                 room_id?, room_source(ai|human)?, room_confidence?, content_hash?, analysed_at?   (D-016)
analysis_jobs    id, inspection_id, status(queued|processing|ready|failed), provider, error, attempts, timestamps
findings         id, inspection_id, room_id, item, condition, severity(low|medium|high|urgent),
                 recommended_action, source(ai|manual), status(open|quote_requested|quote_accepted|resolved),
                 evidence_media_id?, evidence_timestamp_s?, edited_by
reports          id, inspection_id, version, snapshot_json, created_at
share_links      id, report_id, token_hash, expires_at, revoked_at
acknowledgements id, share_link_id, signer_name, signature_data, signed_at
quote_requests   id, finding_id, created_by, status(open|awarded|closed), notes
quote_invites    quote_request_id, trade_id
quotes           id, quote_request_id, trade_id, amount, eta_days, message, status(submitted|accepted|rejected),
                 is_recommended, accepted_by→users?, accepted_at?
analysis_cache   id, content_hash, provider, model, prompt_version, result_json, created_at
room_memory      id, property_id, room_id, summary_json, source_inspection_id, updated_at
```

## Media processing and room allocation
Photos and extracted frames → `AnalysisProvider.allocate()` returns `{room_id, confidence}` per item → stored on the
media row with `room_source=ai`. A manager's choice is stored with `room_source=human` and is never overwritten by a
later run (D-016). Videos are split into frames every 2.5 s with near-duplicates dropped; each frame keeps its timestamp.

## Mock analysis
Built in M4 (`backend/app/analysis/mock.py`). Rooms are matched against the property's own room photos; findings are
picked deterministically (seeded by the image) from a per-room-type catalogue. Same schema a real model must return,
validated by Pydantic before saving (D-016).

## AI memory layer (token saving)
Any provider is wrapped as `CachedAnalysisProvider(provider)`, so the rest of the app is unchanged. Details in decision D-007.
- Near-duplicate video frames are dropped with a perceptual hash before analysis.
- Results are cached by content hash + provider + model + prompt version (`analysis_cache`).
- Per-room summaries of **human-approved** findings (`room_memory`) are sent instead of old photos on the next inspection.
- A stable prompt prefix lets provider-side caching apply; images are downscaled and batched per room.

## Optional upgrade (M12, only if accepted)
Tenant portal and connected repair journey; the idea and the open decisions are in the README under "Suggested upgrades".
It comes after the MVP. How the current design can take it on:

| Part | Fits in by |
|---|---|
| Tenant uploads | A `tenant` role linked to a property, or a private upload link; same upload, storage and media tables |
| AI analyses first | The same `analysis_jobs` queue and `AnalysisProvider`, started by the tenant's upload |
| Landlord and manager confirm | A new approval step on the finding, before a quote is requested |
| Connected tradespeople | The People page (M6b) and quote requests (M8), with links to landlords as well as managers |
| Report at the end | The M7 report, with the decision and accepted quote added |
| Manager as platform admin | A separate admin permission, so managers of other companies stay apart (D-015) |

**Keeping AI cost down with the memory layer (D-007).** Tenant uploads mean more pictures, so a real model would use more
tokens. Already built: near-duplicate frames are dropped, and an identical picture is never analysed twice
(`analysis_cache`). To build with this upgrade, if M10 hasn't already: a short summary per room of what people have
approved (`room_memory`), sent instead of old photos, so the AI only needs to look at what is new.

## Left out (so far)
Payments, native app, production-grade AI, complex team permissions, third-party integrations. A single marketing page was
added for the startup, beyond the brief (D-018).
