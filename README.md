# PandaView

AI-assisted property inspections: upload a walkthrough video or room photos, have the evidence
allocated to rooms and findings drafted, review everything, then share a signable report and
request trade quotes.

> Status: in development. All 8 steps of the core journey work; next is the People page, CI and polish.
> See [docs/PROGRESS.md](docs/PROGRESS.md) for the detailed log.

## What works so far
| # | Core journey step | Status |
|---|---|---|
| 1 | Sign in as manager, landlord or tradesperson; each sees only their own data | Done |
| 2 | Create a property with rooms and photos; start an inspection (check-in, check-out, mid-term, general) | Done |
| 3 | Upload walkthrough video and photos from a phone or computer | Done |
| 4 | Sort pictures into rooms with a confidence score; correct or confirm several at once | Done |
| 5 | Draft findings per room with severity, action and photo or video-moment evidence | Done (simulated AI) |
| 6 | Edit, add and delete findings; nothing is shared automatically | Done |
| 7 | Report: print/PDF, private share link, sign, revoke | Done |
| 8 | Trade quotes: request, submit, compare, contact, accept | Done |

Also built: a marketing page with a clickable sample inspection and an "early pilot" section, and the PandaView logo and
colours across the app.

## How each role uses it
- **Property manager:** adds a property and its rooms, starts an inspection, uploads video or photos, runs the analysis,
  checks the rooms and findings, marks the inspection completed, then creates the report: prints it or saves it as PDF,
  and shares it with a private link that can be revoked. Sends findings to tradespeople for quotes, compares them,
  messages or calls the tradespeople, recommends and accepts one, and marks the repair resolved.
- **Landlord:** read-only. Sees their own properties and the uploaded photos and videos; sees the findings once the manager
  has completed the inspection, then reads and signs the report. Compares the quotes for their properties and can
  accept one (whoever accepts first decides, D-013).
- **Tradesperson:** sees only the jobs sent to them, with the evidence photo. Sends, changes or withdraws a quote and
  messages the manager; never sees other prices. Gets the full address once their quote is accepted.

## Repository layout
```
frontend/   React + TypeScript + Vite + Tailwind
backend/    FastAPI + SQLAlchemy + Alembic + pytest
docs/       Plan, decision log, progress log
```

## Stack
See [docs/PLAN.md](docs/PLAN.md) for the stack, data model and journey, and
[docs/DECISIONS.md](docs/DECISIONS.md) for why each choice was made.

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

**Tests:** `cd backend && pytest` · **Frontend build check:** `cd frontend && npm run build`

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

## AI / mock approach
Pressing **Analyse evidence** on an inspection queues an analysis job; the page shows queued → processing (with steps
and progress) → ready, or failed with a reason and a Retry button. The job:
1. takes a frame from each walkthrough video every 2.5 s (drops near-identical frames, keeps each frame's timestamp);
2. sorts photos and frames into rooms with a confidence score (shaky guesses under 60% are shown in amber);
3. drafts findings (room, item, condition, severity, recommended action, evidence photo or video moment).

Findings are drafts: the manager edits, adds or deletes them, and the landlord sees no AI results until the manager
completes the inspection. A room the manager chose is never changed by the AI (D-017). The AI sits behind `AnalysisProvider` (`backend/app/analysis/types.py`), with two methods. The
default `mock` provider compares evidence with the property's own room photos and picks findings from a catalogue of
typical issues, so it runs offline and gives the same answer every time; a real vision model replaces it by
implementing the same two methods (`ANALYSIS_PROVIDER` setting). Answers are cached by image and model version, so
re-running costs nothing (D-007, D-016).

## Limitations and next steps
- The AI is simulated: rooms are matched by picture similarity and findings come from a catalogue, not from the picture.
- Not built yet: a People page for adding landlords and tradespeople (M6b). Until then managers can invite only the
  demo tradespeople.
- Quotes: no payments, no emails or texts (the app shows phone and email to tap), and no quote documents (D-022).
- No registration; only the demo accounts exist.
- A completed inspection can't be reopened, and a deleted finding can't be restored.
- Report links are not emailed: the manager copies the link or shares it from their phone. Signing records that someone
  read the report; it is not a legally binding e-signature (D-021).
- Online demo on free plans: the server sleeps when unused (first visit takes about a minute) and videos are limited
  to 50 MB online. See [docs/DEPLOY.md](docs/DEPLOY.md).
- The marketing page shows sample results and has no real customers, reviews or prices.

**Next, in order:** M6b People page · M9 CI and mobile polish (deployment done early) · M10 real AI model
· M11 final plan and walkthrough video · M12 (optional) the suggested upgrade below.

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
| Property manager | Manages their own properties and people | Manages the whole platform as its admin |
| Tradesperson | Quotes on requests sent to them (M8) | Connected to both the manager and the landlord |

**AI cost:** more uploads would mean more AI usage. The memory layer keeps it down: identical pictures are never analysed
twice (built), and a short approved summary per room replaces old photos (planned).

**To decide before building it:**
- The landlord would see AI suggestions before a manager has checked them. The MVP deliberately prevents this (D-017), so
  they would need a clear "not checked yet" label.
- With several management companies on the platform, one admin for everything would see all their data. The MVP keeps each
  manager to their own properties (D-015).
- Tenant accounts or private upload links, and rules for storing photos of people's homes (privacy and consent).
