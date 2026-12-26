# PandaView MVP: one-page plan

**Live demo:** https://pandaview.vercel.app · demo logins (one tap on the login page, password `demo1234`):
manager@pandaview.demo, landlord@pandaview.demo, plumber@pandaview.demo (tradesperson), cto@pandaview.demo ·
**Code:** https://github.com/marconipun/pandaview · **Demo videos:** quick demo https://youtu.be/TEOw7FD3J0w ·
full demo (suggested watching) https://youtu.be/d2pZoxB2RoA · details in the README and `docs/DECISIONS.md`.

## Stack and why
- **Website:** React + TypeScript (Vite), Tailwind and shadcn/ui components. Typed, quick to build, mobile-first.
- **API:** FastAPI (Python), SQLAlchemy, Alembic. Python has the best video, image and AI tooling, and FastAPI validates
  every request. All permissions are checked in the API, in one place.
- **Data:** PostgreSQL and a private file bucket on Supabase. Files are served only through short-lived signed links.
- **Hosting:** Vercel, Render and Supabase, all on free plans. A push to `main` deploys.
- **Checks:** 162 automated tests; CI on every push also runs the migrations on a real Postgres and the website build.

## User journey
1. Sign in as manager, landlord or tradesperson; each sees only their own data.
2. The manager creates a property with rooms and starts a check-in, check-out, mid-term or general inspection.
3. Video and photos are uploaded from a phone or computer, in chunks with progress.
4. **Analyse evidence:** queued → processing → ready, or failed with Retry. Pictures are sorted into rooms with a
   confidence score; the manager corrects them, several at once.
5. Findings per room: item, condition, severity, action, and a photo or video moment as evidence.
6. The manager edits, adds and deletes findings. Nothing is shared until they complete the inspection.
7. **Report:** a frozen copy with print / Save as PDF, private read-only links (7/30/90 days, revocable), and
   acknowledgement with a name and an optional drawn signature.
8. **Quotes:** a finding goes to chosen tradespeople. They quote privately, and the manager compares, calls or messages
   them. The manager or the landlord accepts one (first wins), the finding moves to "quote accepted", then "resolved".
9. **People and oversight:** managers add their own landlords and tradespeople with a one-time sign-in link; a CTO sees
   the whole company read-only on a dashboard and can suspend accounts or add managers.

Mobile-first: every page is built and checked at phone size, so a manager can upload and review on site.

## Data model
`users` (role) · `properties` (manager, landlord) → `rooms`, `photos` (reference photos) · `inspections` → `media`
(photo, video or frame; room, room_source ai/human, confidence, timestamp) · `analysis_jobs` (status, step, error) ·
`analysis_cache` · `findings` (room, severity, source ai/manual, status, evidence + timestamp) · `reports` (snapshot) →
`share_links` (token hash, expiry, revoked) and `signatures` · `quote_requests` (one per finding) → `quote_invites`,
`quotes` (pence, days, status), `quote_messages` · `manager_people` (a manager's own people) · `invites` (one-time
sign-in links, hash only) · `users.suspended_at`.

**Permissions and security:** every check is in the API; anything not yours answers "not found"; links and tokens are
stored only as hashes; landlords see no AI results until the manager completes the inspection.

## Processing video and photos, and allocating rooms
Uploads are checked (type, size, video length up to 5 minutes). Photos are re-encoded, which strips GPS data and
rejects fake images. A background job takes a frame from each video every 2.5 seconds and drops near-identical frames
with a perceptual hash. Each frame keeps its timestamp, so a finding can point to "0:15" in the video. Every photo and
frame then gets a room and a confidence score. Guesses under 60% are shown first, for the manager to check. A room the
manager chose is marked `human` and never changed by a later run.

## AI analysis: Gemini, with a mock fallback
The AI sits behind an `AnalysisProvider` interface with two methods: `allocate` (room + confidence) and `find_issues`
(findings). Google Gemini (`gemini-3.5-flash-lite`, free tier) gets each picture once, with one reference photo per
room, and answers the room, confidence and visible issues as schema-checked JSON. When the free limit is reached or
Gemini fails, an offline mock answers instead (it matches room photos and picks from a catalogue of typical issues),
so analysis never stops; the summary says which AI was used. Answers are validated and cached by picture and model.

## Left out
Comparing with the previous inspection, emails and texts (sign-in links for new people are copied or shared),
payments, quote documents, password reset, reopening a completed inspection, legally binding e-signatures, and a native app. A
marketing page and a CTO admin role (company insights, accounts) were added for the startup, beyond the brief.
