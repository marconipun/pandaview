# Decision log

Short records of important technical decisions: what we chose, what else we considered, and why.

---

## D-001 — Monorepo with `frontend/`, `backend/`, `docs/`
**Date:** 2026-12-20
**Decision:** One repository holding both apps and the docs.
**Why:** One link for reviewers, one CI pipeline, docs versioned alongside the code.

## D-002 — FastAPI (Python) backend over Spring Boot
**Date:** 2026-12-20
**Alternatives:** Spring Boot (Java), Express (Node).
**Why:** Free hosting tiers give ~512 MB RAM, where Spring Boot is heavy and slow to cold-start.
The AI SDKs (Gemini, Groq) and video tooling (ffmpeg) are Python-first. Less code to explain live.

## D-003 — Supabase for Postgres and file storage, own auth in FastAPI
**Date:** 2026-12-20
**Alternatives:** Supabase Auth with row-level security; Firebase; Neon + Cloudflare R2.
**Why:** Supabase gives free managed Postgres and private storage in one place. Auth is kept in
FastAPI so every permission rule lives and is tested in one backend layer.

## D-004 — Swappable AI behind an `AnalysisProvider` interface
**Date:** 2026-12-20
**Decision:** Mock provider first (default); Gemini Flash free tier as the real provider;
Groq as fallback. Chosen by environment variable.
**Why:** The brief requires a structured mock that a real model can replace. Results are stored
as data, never hard-coded into the report page. Paid models later = add one provider class.
**Note:** Gemini's free tier may use submitted content to improve Google products — acceptable for
demo media, must change for production.

## D-005 — Manager-centric permissions
**Date:** 2026-12-20
**Decision:** Managers own properties and inspections; landlords read their linked properties and
sign reports; tradespeople see only quote requests addressed to them. Only managers accept quotes.
**Why:** Simple, clear data boundaries that are easy to enforce and test.

## D-006 — Private repository
**Date:** 2026-12-20
**Decision:** Private GitHub repo under the developer's account; founder invited as collaborator.
**Why:** The brief says IP/ownership is agreed separately in writing; private until then.

## D-007 — Memory layer to reduce AI token usage
**Date:** 2026-12-20
**Decision:** Wrap any AI provider in a `CachedAnalysisProvider` backed by Postgres, with five parts:
1. **Frame de-duplication:** a perceptual hash (`imagehash`) drops near-identical video frames before analysis.
2. **Result cache** (`analysis_cache`): content hash + provider + model + prompt version → stored result. A repeat costs no API call.
3. **Room memory** (`room_memory`): a compact summary per room, built only from **human-approved** findings. It is sent with the next inspection instead of old photos, which makes check-in vs. check-out comparison cheap.
4. **Prompt-prefix caching:** fixed instructions and the output schema always go first, so provider-side caching (Gemini implicit caching, Groq prompt caching) applies.
5. **Smaller inputs:** images downscaled to about 768 px and frames batched per room.

**Alternatives:** Hosted memory services (Mem0, Zep), which add an external dependency and cost; no caching at all.
**Why:** Keeps free-tier usage low now and paid usage low later. It needs no extra service, works with the mock provider so it is testable without API cost, and only human-approved data enters memory, so AI mistakes don't carry over.
**When:** Interface and tables in M4; real savings from M10 (Gemini/Groq). Optional later: pgvector similarity search over past findings.

## D-008 — Component-based frontend with shadcn/ui
**Date:** 2026-12-20
**Decision:** Build the UI from components. Building blocks come from shadcn/ui (Radix-based, Nova preset), which copies
each component's source into `src/components/ui/` as our own Tailwind file. Feature components sit in
`src/components/<feature>/`; pages only combine components and load data.
**Alternatives:** Material UI / Chakra (installed libraries, styled by overriding from outside); writing every component by hand.
**Why:** Components are easy to edit because they are plain files in the repo. Accessibility (keyboard, screen readers)
comes built in, it uses Tailwind as planned, and it adds no runtime library we can't change.

## D-009 — SQLite for local development, Postgres (Supabase) when shared or deployed
**Date:** 2026-12-20
**Decision:** `DATABASE_URL` defaults to a local SQLite file. The deployed app uses Supabase Postgres.
Alembic migrations use batch mode so they run on both.
**Why:** Anyone can clone and run the app with no database setup or keys. Tests use in-memory SQLite and run fast.
**Watch out for:** differences between the two (e.g. enum types, case-sensitive text). Migrations should also be run against Postgres before deployment (M9).

## D-010 — Other people's records return 404, not 403
**Date:** 2026-12-20
**Decision:** If a user asks for a property, room or inspection they may not see, the API answers 404 Not Found.
403 is used only when the user can see the record but their role may not change it (e.g. a landlord editing a linked property),
or when their role has no access to that area at all (tradespeople and properties).
**Why:** A 403 would confirm that the id exists, which leaks information about other managers' portfolios. All checks live in
`backend/app/access.py` so every route applies the same rule.

## D-011 — React Query for server data in the frontend
**Date:** 2026-12-20
**Decision:** Pages read and change server data through hooks in `src/lib/queries.ts` built on TanStack React Query.
**Alternatives:** `useEffect` + `fetch` in each page; Redux.
**Why:** Loading and error states, caching, and refreshing lists after a change come for free and work the same on every page.
Signing out clears the cache, so the next user never sees the previous user's data.

## D-012 — Photo storage, signed links and image clean-up
**Date:** 2026-12-20
**Decision:** All media goes through one `Storage` interface (`backend/app/storage.py`). Locally, files are saved in
`backend/media/` (git-ignored) and served by `/media/...` only with a valid HMAC signature that expires after an hour.
The deployed app will use a private Supabase bucket and its own signed URLs behind the same interface (M9).
Every uploaded photo is decoded and re-encoded as JPEG (max 2000 px, plus a 480 px thumbnail).
**Why:** Media is never publicly listable, and links that leak stop working. Re-encoding rejects files that only pretend to be
images, fixes phone rotation, and strips EXIF metadata such as GPS location from tenants' homes. Thumbnails keep pages fast on
phones. Inspection uploads in M3 reuse the same storage.
**Notes:** Photos belong to a property and optionally to a room; deleting a room keeps its photos on the property.
HEIC (iPhone) photos are accepted and converted.

## D-013 — Manager or landlord can accept a quote
**Date:** 2026-12-20
**Decision:** The landlord linked to a property can see the quotes for it and accept one, as the manager can. Whoever accepts
first decides: the other quotes are declined and the finding moves to "quote accepted". The manager can mark one quote as
"Recommended". The app records who accepted and when. With no landlord linked, only the manager can accept. Creating quote
requests and inviting tradespeople stays with the manager.
**Why:** The landlord pays for the repair, so they should be able to approve it, without the manager having to relay every
quote. Chosen by the product owner over an approval-limit model.
**Later option:** a per-property limit under which the manager accepts alone and above which the landlord must approve
(common in UK letting agreements). Not in the MVP.

## D-014 — Chunked uploads for inspection evidence; videos kept as uploaded
**Date:** 2026-12-20
**Decision:** Inspection photos and videos are uploaded in chunks (8 MB): the app declares the file, sends each chunk,
then asks the server to check and store it. Videos are limited to 5 minutes and 400 MB (set by the product owner; both are
settings) and must be real MP4, MOV or WebM files, checked with the ffmpeg bundled in `imageio-ffmpeg`. They are stored as
uploaded, with a poster frame; frames for analysis are extracted in M4. A completed inspection's evidence is locked.
**Why:** Walkthrough videos are large and are often filmed on phones with weak signal: chunks give real progress and let a
single failed piece be retried instead of the whole file. Keeping the original video avoids slow re-encoding on a free
server. On deployment (M9) the same flow will hand the browser short-lived signed URLs to upload straight to the private
Supabase bucket, because the free Render plan can't receive large uploads itself.
**Notes:** HEVC videos from some iPhones may not play in every desktop browser (they are still stored and analysed);
"Most compatible" camera format avoids this.

## D-015 — Managers manage their own people; no platform admin in the MVP
**Date:** 2026-12-20
**Decision:** The manager is the lead user of their own business on PandaView, not an admin of the whole platform. A
"People" page (milestone M6b, after M4–M6) will let a manager create or invite landlord and tradesperson accounts, edit
them and link landlords to properties. Each manager sees only their own people and properties. A platform-wide admin role
is left out.
**Why:** The brief defines three roles (manager, landlord/viewer, tradesperson) and lists complex team permissions as out
of scope. Today landlord and trade accounts exist only through the seed script, which a working product can't rely on.
Chosen by the product owner over a platform admin role or no change.
**Later option:** a platform admin role (all managers, usage, support) for a production version.

## D-016 — Analysis runs as a queued job; room choice lives on the media row; mock provider
**Date:** 2026-12-20
**Decision:**
- **Jobs:** "Analyse" creates a row in `analysis_jobs` (queued → processing → ready | failed, with step and progress).
  A small worker thread in the API process runs queued jobs; jobs left "processing" by a restart are queued again. A
  failed job shows its reason and is retried by starting a new one. Each run only handles evidence that is new since
  the last run, so adding files later is cheap and earlier results don't change.
- **Video frames:** ffmpeg takes a frame every 2.5 s (at most 120 per video), with the real timestamp of each;
  near-identical frames are dropped (difference hash, D-007). Frames are stored as `media` rows of kind `frame` linked
  to their video, so a finding can point at the exact moment.
- **Room choice on the media row** (`room_id`, `room_source` ai|human, `room_confidence`) instead of the separate
  `allocations` table in the plan's draft data model. Each file has exactly one current room, so one table is simpler
  and the manager's choice (`human`) is never overwritten by a re-run. Clearing a room hands the file back to the AI.
- **Provider interface:** `AnalysisProvider` with `allocate(image, rooms)` and `find_issues(image, room)`; every answer
  is validated with Pydantic before it is saved, and wrapped in `CachedProvider` (`analysis_cache`, D-007).
- **Mock provider:** compares each photo or frame with the property's own room photos (colour histogram and a small
  layout image) and turns the similarity into a confidence; with no room photos it guesses with low confidence.
  Findings are picked deterministically (seeded by the image) from a catalogue of typical issues per room type, and are
  always drafts for human review.
**Why:** The brief asks for visible processing states, a mock that a real model can replace, and human review. A
database-backed queue needs no extra service on the free hosting plan and moves to a separate worker later unchanged.
**Later:** a real vision model (M10) implements the same two methods; a separate worker process if jobs grow.

## D-017 — How the manager's review works; AI results stay private until completion
**Date:** 2026-12-21
**Decision:**
- Landlords get nothing the AI produced until the inspection is completed. The server enforces this.
- Only the inspection's manager can edit, add or delete findings, and only until completion. `edited_by` records that a
  person changed an AI draft; findings added by hand have source `manual`.
- "Whole property" (no single room) is an answer the manager can choose and confirm. This replaces the D-016 rule that
  clearing a room hands the file back to the AI.
- Moving a picture moves the untouched AI findings that use it as evidence. A finding the manager edited or added stays
  in the room they gave it.
- Room changes are refused while an analysis is running, so a correction can't be lost.
- A deleted finding does not come back on a re-run, because each file is only analysed once. A new photo of the same
  problem can still produce a new draft.
**Why:** The brief requires human review before anything is shared, and the reviewer's work must never be overwritten.
**Trade-off:** no undo and no history of earlier wording; a completed inspection can't be reopened to fix a finding.

## D-018 — One marketing page inside the app, with labelled sample data
**Date:** 2026-12-21
**Decision:** Visitors see a marketing page at `/` with a Log in button; signed-in users see their dashboard at the same
address. The sample inspection is marked as made up, features that aren't built say "Coming soon", and there are no
invented customers, reviews or prices. There is no registration button.
**Why:** The product owner wants it for the startup; the assessment brief doesn't ask for it. Keeping it in the same
frontend means one deployment and one design. Invented reviews or numbers on a real company's site would mislead people.
**Trade-off:** a page rendered in the browser is weaker for search engines than a static site; it can move to its own
site later. Registration waits until it is decided who may sign up (D-015: managers add their own people).

## D-019 — Brand: the real logo, with navy, lime and white
**Date:** 2026-12-21
**Decision:** The PandaView logo replaces the placeholder panda-in-a-house mark. It is redrawn as a vector in
`components/brand/Logo.tsx` and `public/favicon.svg`, without the glow around the eye. The theme in `index.css` follows it:
navy `#1b2330`, lime `#a9cf2c`, white. This replaces the earlier green, white and black theme.
**Rule:** lime (`brand`) is for fills and for text on navy. Text and icons on white use the darker `brand-strong`,
because the logo lime is too pale to read there. Text on lime is navy.

## D-020 — Online demo: Vercel, Render and Supabase, uploads through the server
**Date:** 2026-12-22
**Decision:** Deployment was brought forward from M9 so the CEO can open PandaView on her phone. Website on Vercel,
API on Render (`render.yaml`), Postgres and a private bucket on Supabase (`SupabaseStorage` in `storage.py`, which creates
the bucket if missing and reuses each signed link until 10 minutes before it expires). The online demo keeps the
one-tap demo logins (`SHOW_DEMO_ACCOUNTS`). Online videos are limited to 50 MB, the free Supabase file limit.
**Change from D-014:** uploads still go through the API in 8 MB chunks instead of straight from the browser to the
bucket. Render accepts 8 MB requests, the flow is already tested, and it needed no new browser code. Direct uploads can
follow if uploads feel slow online.
**Alternatives:** a temporary Cloudflare tunnel from the developer's computer (works only while it is on); compressing
videos on the server to fit 50 MB (too slow on a free server); splitting stored videos (playback becomes complex).
**Checked:** all server tests, plus new tests for the Supabase storage against a fake Supabase. Migrations had not yet
been run on Postgres locally; the first Render start runs them on Supabase.

## D-021 — Reports: a frozen copy, hashed share links, browser printing
**Date:** 2026-12-24
**Decision:**
- A report is made once, from a completed inspection, and stores a copy of what it shows (`reports.snapshot_json`).
  What someone acknowledged can't change afterwards. Photos are stored as file keys and turned into short-lived links
  each time the report is opened.
- Share links use a random 256-bit token (`secrets.token_urlsafe(32)`). Only its SHA-256 hash is stored, so a database
  leak doesn't reveal working links, and the full link is shown to the manager once. Links expire after 30 days by
  default (7 or 90 to choose) and can be revoked. Unknown, expired and revoked links all give the same "no longer
  available" answer. The public page and its answers are marked noindex, no-store and no-referrer.
- PDF comes from the browser's print window ("Save as PDF") with a print layout, not from a PDF made on the server.
- Acknowledgement is a tick, a typed name and an optional drawn signature (re-encoded as PNG on the server), with the
  time and whether it came through a link or the app. It is a record that someone read the report, not a legally
  binding e-signature.
**Alternatives:** making PDFs on the server (WeasyPrint or a headless browser: heavy on a free server, and the result
looks the same); storing tokens in plain text (simpler, but a leak would expose every link); a regenerated "live"
report (could change after someone signed it).
**Not included:** emailing the link (the manager copies or shares it), and e-signature providers.

## D-022 — Trade quotes: one request per finding, private quotes, first acceptance wins
**Date:** 2026-12-24
**Decision:**
- A finding of a completed inspection has at most one quote request. The manager invites tradespeople to it and can
  invite more until a quote is accepted. Prices are stored in pence.
- A tradesperson sees only requests they were invited to, only their own quote and their own messages. The property's
  full address is shown to them once their quote is accepted; until then they see the property name and the room.
- Contact is tap-to-call and tap-to-email from the stored phone and email, plus a private message thread per
  tradesperson on each request (the landlord can read it, only the manager and that tradesperson write).
- Accepting follows D-013: the manager or the linked landlord. The request is claimed with one conditional update
  (`status = 'open'`), so two people accepting at once can't both win. Other quotes become "declined"; the finding
  moves to "quote accepted", and the manager marks it "resolved" when the work is done.
- Statuses are plain text columns, not database enums, so migration 0007 runs unchanged on SQLite and Postgres.
**Alternatives:** an open marketplace where any tradesperson can quote (not wanted: managers choose their own people,
D-015); emails or texts for each step (needs a mail provider; later); several requests per finding (simpler to
keep one and invite more people to it).
**Not included:** payments, quote documents or photos from tradespeople, and inviting tradespeople who don't have an
account yet (the People page, M6b).

## D-023 — People: each manager's own list, one-time sign-in links, no emails
**Date:** 2026-12-24
**Decision:**
- A `manager_people` table links a manager to each landlord and tradesperson they work with, with a private note and
  a pause date. Landlord and tradesperson pickers, and the jobs a tradesperson sees, follow these links.
- Adding a new email creates the account with no password (`activated_at` empty, so it can't sign in) and a one-time
  link: a random 256-bit token, stored only as a SHA-256 hash, valid 7 days, used once. The manager copies or shares
  it; PandaView sends nothing. Opening it sets the password and signs the person in.
- An email that already has a landlord or tradesperson account is linked, not duplicated; another role is refused.
- Safety: once a person has set a password, managers can't make new links for them or change their name, email or
  phone (a manager could otherwise take over the account); pausing is per manager, so it never locks someone out of
  other managers' work; a landlord linked to a property can't be paused or removed until unlinked.
- Migration 0008 links every existing manager to every existing landlord and tradesperson, so nothing disappears.
**Alternatives:** emailed invitations (needs a mail provider and domain; later); managers choosing the password
(they would know it); a global "disable account" switch (one manager could lock someone out for everyone).
**Not included:** emails, self-registration, password reset, and removing an account entirely.

## D-024 — Real AI: Gemini free tier, with the mock as fallback
**Date:** 2026-12-24
**Decision:**
- `ANALYSIS_PROVIDER=gemini` uses Google Gemini (`gemini-3.5-flash-lite`, configurable with `GEMINI_MODEL`) through
  its REST API with `httpx`; no SDK. Answers are forced to JSON with a schema, trimmed and validated (D-007).
- Gemini is sent the full picture shrunk to 1024 px (the mock keeps 480 px thumbnails, so demo data is unchanged), with
  an inspector's checklist that includes minor and tenant-care issues but forbids inventing what isn't visible.
- One request per picture: the picture, one reference photo per room and the list of rooms; Gemini returns the room,
  confidence and up to 4 issues. The issues are reused if the picture stays in a room of that type, otherwise asked again.
- Requests are at least 4 s apart (15 a minute). A short "slow down" answer is waited out once; a used-up limit makes
  the mock answer until it resets; any other error uses the mock for that picture. A job never fails because of Gemini.
- Gemini and the mock are cached separately, so a mock answer is never kept as a Gemini one. The job records which was
  used and the summary tells the manager.
- The demo seed always uses the mock, so demo data does not depend on the key or the quota.
- The key is a server setting only (backend/.env, ignored by git; Render Environment online).
**Alternatives:** Groq or a second model as fallback (one more key and set of limits; the mock is free and always
there); one request per question (twice the requests against the free limit); the Google SDK (a large dependency for
one HTTP call).
**Not included:** comparing with the previous inspection, paid tier settings, and learning from manager corrections.

## D-025 — CTO: a company admin above managers, read-only on the work
**Date:** 2026-12-25
**Decision:**
- A fourth role, `cto`, the highest priority. It changes D-015 ("no platform admin") at the owner's request; the brief
  lists complex team permissions as out of scope, so this is an extra for the startup, kept deliberately simple.
- Insights: `/admin/insights` counts across every manager (properties, inspections by stage, reports signed, findings
  by severity and repair status, top issues, quotes, accepted value, days to accept, people, AI provider per analysis,
  six months of activity, a row per manager). Computed on request; no extra tables.
- Oversight without doing managers' work: the CTO reads every property, inspection (with AI drafts), report and
  quote, but every change still goes through the manager-only routes, so the CTO can't edit, accept or sign.
- Accounts: the CTO lists everyone, suspends or reactivates managers, landlords and tradespeople (`suspended_at`:
  signed out at once, can't sign in, history kept), and adds managers with the same one-time link as D-023. CTO
  accounts can't be suspended.
- Public demo safety: anyone can tap the demo CTO login, so the demo CTO sees only the demo company (managers with a
  `@pandaview.demo` email and their people) and can't change accounts; demo accounts can never be suspended.
- Migration 0009 adds the role (Postgres enum value; SQLite stores text) and `users.suspended_at`.
**Alternatives:** a CTO with full write access (would bypass the manager's review and the landlord's decisions);
per-permission team roles (out of scope); deleting accounts (suspending is reversible and keeps the history).
**Not included:** several companies, audit logs of admin actions, removing CTOs, exporting insights.
