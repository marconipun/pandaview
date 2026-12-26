# PandaView

[![CI](https://github.com/marconipun/pandaview/actions/workflows/ci.yml/badge.svg)](https://github.com/marconipun/pandaview/actions/workflows/ci.yml)

AI-assisted property inspections: upload a walkthrough video or room photos, have the evidence
allocated to rooms and findings drafted, review everything, then share a signable report and
request trade quotes.

**Live demo:** https://pandaview.vercel.app · demo logins below (one tap on the login page) ·
**Demo videos:** [Quick demo](https://youtu.be/TEOw7FD3J0w) · [Full demo (suggested watching)](https://youtu.be/d2pZoxB2RoA) ·
**One-page plan:** [docs/PLAN-ONE-PAGE.md](docs/PLAN-ONE-PAGE.md) · **Walkthrough script:**
[docs/WALKTHROUGH-SCRIPT.md](docs/WALKTHROUGH-SCRIPT.md)

> Status: all 8 steps of the assessment's core journey work end to end, online and locally.
> See [docs/PROGRESS.md](docs/PROGRESS.md) for the detailed log and [docs/DECISIONS.md](docs/DECISIONS.md) for why.

## What works
| # | Core journey step | Status |
|---|---|---|
| 1 | Sign in as manager, landlord or tradesperson; each sees only their own data | Done |
| 2 | Create a property with rooms and photos; start an inspection (check-in, check-out, mid-term, general) | Done |
| 3 | Upload walkthrough video and photos from a phone or computer | Done |
| 4 | Sort pictures into rooms with a confidence score; correct or confirm several at once | Done |
| 5 | Draft findings per room with severity, action and photo or video-moment evidence | Done (Gemini, with an offline mock as fallback) |
| 6 | Edit, add and delete findings; nothing is shared automatically | Done |
| 7 | Report: print/PDF, private share link, sign, revoke | Done |
| 8 | Trade quotes: request, submit, compare, contact, accept | Done |
|   | People: managers add their own landlords and tradespeople with a one-time sign-in link | Done |

Also built, beyond the brief (which lists a marketing site as out of scope): a marketing page for the startup with a
clickable sample inspection, and the PandaView logo and colours across the app.
Also beyond the brief (which lists complex team permissions as out of scope): a **CTO** role for the company admin,
with a company dashboard and an Accounts page (D-025).

## How each role uses it
- **Property manager:** adds a property and its rooms, starts an inspection, uploads video or photos, runs the analysis,
  checks the rooms and findings, marks the inspection completed, then creates the report: prints it or saves it as PDF,
  and shares it with a private link that can be revoked. Sends findings to tradespeople for quotes, compares them,
  messages or calls the tradespeople, recommends and accepts one, and marks the repair resolved. Adds their own
  landlords and tradespeople on the **People** page: each gets a one-time link to set a password (copied or shared
  from the phone; nothing is emailed), and can be paused or removed for that manager only (D-023).
- **Landlord:** read-only. Sees their own properties and the uploaded photos and videos; sees the findings once the manager
  has completed the inspection, then reads and signs the report. Compares the quotes for their properties and can
  accept one (whoever accepts first decides, D-013).
- **Tradesperson:** sees only the jobs sent to them, with the evidence photo. Sends, changes or withdraws a quote and
  messages the manager; never sees other prices. Gets the full address once their quote is accepted.
- **CTO (company admin, the highest role):** a company dashboard with insights across all managers (properties,
  inspections by stage, findings by severity, repairs, common issues, quotes and accepted work, people, which AI did
  the work, and a table per manager). Opens every property, inspection, report and quote read-only, including AI
  drafts. On **Accounts** sees everyone, suspends or reactivates any manager, landlord or tradesperson for the whole
  company, and adds managers with a one-time sign-in link. CTO accounts can't be suspended. The public demo CTO sees
  the demo company only and can't change accounts, and demo accounts can never be suspended (D-025).

## Repository layout
```
frontend/   React + TypeScript + Vite + Tailwind
backend/    FastAPI + SQLAlchemy + Alembic + pytest
docs/       Plan, decision log, progress log
```

## Stack and why
| Layer | Choice | Why |
|---|---|---|
| Website | React 19 + TypeScript, Vite, Tailwind CSS v4, shadcn/ui, React Query | Typed and fast to build; components we own and can edit; mobile-first styling; server data cached and refreshed in one place |
| API | FastAPI (Python 3.12), Pydantic, SQLAlchemy 2, Alembic | Validation built in; Python has the best video and image tools (ffmpeg, Pillow) and AI SDKs; migrations for every schema change |
| Database | PostgreSQL on Supabase online, SQLite file locally | Relational data with real constraints and foreign keys; nothing to install for local work |
| Files | Private Supabase bucket online, a local folder locally, behind one `Storage` interface | Media is never public: every picture or video is served through a short-lived signed link |
| Sign-in | Own JWT sign-in, bcrypt password hashes | Every permission is checked in the API, in one place (`app/access.py`), not in the browser |
| AI | `AnalysisProvider` interface: Google Gemini (`gemini-3.5-flash-lite`, free tier) with an offline `mock` as fallback | The model can change without touching the rest of the app; the demo keeps working when the free limit runs out |
| Video | ffmpeg from the `imageio-ffmpeg` package | Frames with timestamps become evidence; nothing extra to install |
| Jobs | `analysis_jobs` table and a background worker in the API | Visible queued → processing → ready/failed states, with Retry; can move to its own worker later |
| Hosting | Vercel (website), Render (API), Supabase (data and files) | All free plans; push to `main` deploys both (D-020) |
| Tests and CI | pytest (162 tests), GitHub Actions | The important logic (permissions, uploads, analysis, findings, reports, share links, quotes), checked on every push together with the migrations and the website build |

## Running locally
Needs Python 3.12 and Node 20+. Local development uses a SQLite file, so no database setup is needed.

**Backend** (http://localhost:8000, API docs at `/docs`):
```bash
cd backend
python -m venv .venv
.venv/Scripts/activate            # Windows (macOS/Linux: source .venv/bin/activate)
pip install -r requirements-dev.txt
cp .env.example .env              # then set JWT_SECRET
alembic upgrade head              # create tables
python -m app.seed                # demo users, sample properties, photos and inspection evidence
uvicorn app.main:app --reload
```

**Frontend** (http://localhost:5173):
```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

Visitors see the marketing page at `/`; its Log in button leads to `/login`. Signed-in users get their dashboard at `/`.

Uploaded files are kept in `backend/media/` (git-ignored). Video checks use the ffmpeg that comes with the
`imageio-ffmpeg` package, so nothing else needs installing. Demo photos are CC0; see `backend/app/demo_assets/CREDITS.md`.

**Tests:** `cd backend && pytest` · **Frontend build check:** `cd frontend && npm run lint && npm run build`

**CI:** every push and pull request runs the server tests, every database migration on a real Postgres (up, demo
data, down and up again) and the website lint and build on GitHub Actions (`.github/workflows/ci.yml`).

## Frontend structure
UI is built from components (see D-008):
```
src/index.css              theme: logo navy, lime and white (D-019)
src/components/ui/         shadcn/ui building blocks (Button, Card, Input…), our own editable files
src/components/<feature>/  feature components built from the blocks (auth/, layout/, inspections/, marketing/…)
src/pages/                 thin pages that combine components
src/lib/                   API client, auth context, React Query data hooks (queries.ts), shared types
```
Add a new building block with `npx shadcn@latest add <name>` (for example `dialog`).

## Database structure
Tables (SQLAlchemy models in `backend/app/models/`, migrations in `backend/alembic/versions/`):

| Table | What it holds | Key columns |
|---|---|---|
| `users` | Everyone who signs in | email, password_hash, name, role (manager, landlord, trade, cto), phone, trade_type, created_by, activated_at (empty until the password is set), suspended_at |
| `properties` | A managed property | manager_id → users, landlord_id → users (optional), name, address |
| `rooms` | Rooms of a property | property_id, name, kind (kitchen, bedroom…), sort_order |
| `photos` | Reference photos of the property and its rooms | property_id, room_id, storage_key, thumb_key, is_cover |
| `inspections` | One visit | property_id, type (check-in, check-out, mid-term, general), status (draft → in progress → in review → completed) |
| `media` | Inspection evidence: photos, videos and frames taken from videos | inspection_id, kind, status, storage_key, room_id, room_source (ai or human), room_confidence, parent_video_id, timestamp_s, content_hash, analysed_at |
| `analysis_jobs` | One analysis run | inspection_id, status (queued, processing, ready, failed), step, progress, error, attempts, summary |
| `analysis_cache` | AI answers by picture and model version, so nothing is analysed twice | key, provider, result_json |
| `findings` | Issues per room | inspection_id, room_id, item, condition, severity, recommended_action, source (ai or manual), edited_by, status (open → quote requested → quote accepted → resolved), evidence_media_id, evidence_timestamp_s |
| `reports` | A frozen copy of a completed inspection | inspection_id (one each), snapshot_json, created_by |
| `share_links` | Read-only report links | report_id, token_hash (SHA-256 only), expires_at, revoked_at, last_opened_at, open_count |
| `signatures` | Acknowledgements | report_id, share_link_id or user_id, name, image_key (drawn signature), signed_at |
| `quote_requests` | A finding sent out for quotes | finding_id (one each), note, needed_by, status (open, accepted), accepted_by, accepted_at |
| `quote_invites` | Tradespeople asked to quote | request_id, trade_id |
| `quotes` | A tradesperson's price | request_id, trade_id, amount_pence, days, earliest_start, message, status (submitted, withdrawn, accepted, declined), recommended |
| `quote_messages` | Manager ↔ tradesperson messages per request | request_id, trade_id, sender_id, body |
| `manager_people` | A manager's own landlords and tradespeople | manager_id, person_id, note (private), paused_at |
| `invites` | One-time sign-in links for new people | user_id, token_hash (SHA-256 only), expires_at, used_at, created_by |

Deleting a property removes everything under it, including the stored files.

## Security in short
- Every route checks the role and ownership in the API; anything a user may not see answers 404, so ids don't leak.
- Landlords see no AI output until the manager completes the inspection; tradespeople see only jobs sent to them, by
  managers who haven't paused them. Managers see only their own people.
- Sign-in links for new people are one-time, expire after 7 days and are stored only as hashes. Once someone has set
  a password, only they can change their name, email and phone.
- Files are private and served through short-lived signed links. Share-link tokens are random (256 bits) and stored
  only as hashes. Uploads are checked (type, size, length) and images are re-encoded.
- No keys in the code or the website: secrets are environment variables on Render (`backend/.env.example` lists them).

## Online demo
https://pandaview.vercel.app (website on Vercel, API on Render, data and files on Supabase). How it is set up:
[docs/DEPLOY.md](docs/DEPLOY.md).

## Demo logins
All demo accounts use the password `demo1234`. The login page has one-click buttons for them, also online.

| Role | Email |
|---|---|
| Property manager | manager@pandaview.demo |
| Landlord | landlord@pandaview.demo |
| Tradesperson (plumbing) | plumber@pandaview.demo |
| Tradesperson (electrical) | electrician@pandaview.demo |
| CTO (company admin) | cto@pandaview.demo |

## AI approach (Gemini, with a mock fallback)
Pressing **Analyse evidence** on an inspection queues an analysis job; the page shows queued → processing (with steps
and progress) → ready, or failed with a reason and a Retry button. The job:
1. takes a frame from each walkthrough video every 2.5 s (drops near-identical frames, keeps each frame's timestamp);
2. sorts photos and frames into rooms with a confidence score (shaky guesses under 60% are shown in amber);
3. drafts findings (room, item, condition, severity, recommended action, evidence photo or video moment).

Findings are drafts: the manager edits, adds or deletes them, and the landlord sees no AI results until the manager
completes the inspection. A room the manager chose is never changed by the AI (D-017). The AI sits behind
`AnalysisProvider` (`backend/app/analysis/types.py`), with two methods: `allocate` (room and confidence) and
`find_issues` (findings). Two providers implement it:
- **Gemini** (`analysis/gemini.py`, `ANALYSIS_PROVIDER=gemini`): each picture is sent once, with one reference photo
  per room, and Gemini answers the room, its confidence and up to 4 visible issues as JSON checked against a schema.
  It works from an inspector's checklist (damage, wear, damp, fittings, and tenant-care issues such as clothes on
  radiators or blocked heaters), reports only what it can see, and returns nothing when the room is in good order.
  It gets the full picture (up to 1024 px), not the thumbnail. Requests are spaced out to
  stay under the free per-minute limit; called over HTTPS with `httpx`, no SDK.
- **Mock** (`analysis/mock.py`, the default and the fallback): compares pictures with the property's own room photos
  and picks findings from a catalogue of typical issues, offline and repeatable. The demo data is always made with it.

When Gemini's free limit is reached, the mock answers until the limit resets; any other Gemini error (timeout, server
error, unreadable answer) uses the mock for that one picture, so an analysis never fails because of the model. The
summary says which AI did the work, e.g. "Analysed by Gemini" (D-024). Answers are cached by picture, provider and
model version, so re-running costs nothing (D-007, D-016). Without a `GEMINI_API_KEY` the mock is used.

## Limitations and next steps
- Gemini's free tier has daily limits, after which the mock takes over until the limit resets, and Google may use what
  is sent on the free tier to improve its products: fine for demo pictures, but real tenants' homes need the paid tier.
- People: sign-in links are not emailed (the manager copies or shares them), and there is no password reset yet.
- Quotes: no payments, no emails or texts (the app shows phone and email to tap), and no quote documents (D-022).
- No self-registration: managers are added by a CTO, and landlords and tradespeople join through a manager.
- A completed inspection can't be reopened, and a deleted finding can't be restored.
- Report links are not emailed: the manager copies the link or shares it from their phone. Signing records that someone
  read the report; it is not a legally binding e-signature (D-021).
- Online demo on free plans: the server sleeps when unused (first visit takes about a minute) and videos are limited
  to 50 MB online. See [docs/DEPLOY.md](docs/DEPLOY.md).
- The marketing page shows sample results and has no real customers, reviews or prices.

## What I would build next
1. **Comparing with the last inspection:** send Gemini a short summary of each room's approved findings from the
   previous visit, so it can say what is new or worse (D-007), and let managers mark wrong AI findings to improve prompts.
2. **Email or text notifications** for new quote requests, quotes, accepted quotes, shared reports and sign-in links,
   plus password reset.
3. **A browser test of the full journey** in CI, next to the server tests (CI itself is built).
4. **Uploads straight to storage** from the phone, and video compression, for long walkthroughs on slow connections.
5. **Reopening a completed inspection** with a new report version, and a history of changes to findings.
6. Optional, if wanted: the tenant portal described below (M12).

## Suggested upgrades (beyond the MVP)
Ideas for the full product. None of this is built, and it is not part of the assessment brief. It is kept as optional task
M12, to start only if it is accepted; [docs/PLAN.md](docs/PLAN.md) shows how it fits the current design.

### Tenant portal and a connected repair journey
Today the manager uploads everything. In this version the tenant reports a problem directly, and everyone involved is
connected on one platform:

1. **Tenant** uploads photos or video of the problem in their own portal.
2. **Landlord** sees the upload for their property.
3. **AI** analyses it first and suggests what needs fixing.
4. **Landlord and manager** confirm together whether the repair should go ahead.
5. **Tradespeople** connected to that manager and landlord receive the request and send a quote for the fix.
6. **Report** is generated with the evidence, the decision and the quote.

| Role | In the MVP | In this upgrade |
|---|---|---|
| Tenant | Not included | Own portal; uploads photos and video |
| Landlord | Views results after the manager's review | Sees tenant uploads and confirms repairs with the manager |
| Property manager | Manages their own properties and people | Also works with tenants' reports; the CTO stays the company admin |
| Tradesperson | Quotes on requests sent to them (M8) | Connected to both the manager and the landlord |

**AI cost:** more uploads would mean more AI usage. The memory layer keeps it down: identical pictures are never analysed
twice (built), and a short approved summary per room replaces old photos (planned).

**To decide before building it:**
- The landlord would see AI suggestions before a manager has checked them. The MVP deliberately prevents this (D-017), so
  they would need a clear "not checked yet" label.
- With several management companies on the platform, each company needs its own CTO who sees only that company. Today
  each manager sees only their own properties, and the CTO sees the whole company read-only (D-015, D-025).
- Tenant accounts or private upload links, and rules for storing photos of people's homes (privacy and consent).
