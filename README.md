# PandaView

AI-assisted property inspections: upload a walkthrough video or room photos, have the evidence
allocated to rooms and findings drafted, review everything, then share a signable report and
request trade quotes.

> Status: early development. Working today: properties, inspections, uploads, AI room sorting and draft findings
> (simulated AI), room correction and findings review. Next: reports, then trade quotes.
> See [docs/PROGRESS.md](docs/PROGRESS.md).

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
src/components/ui/         shadcn/ui building blocks (Button, Card, Input…), our own editable files
src/components/<feature>/  feature components built from the blocks (auth/, layout/, inspections/, marketing/…)
src/pages/                 thin pages that combine components
src/lib/                   API client, auth context, React Query data hooks (queries.ts), shared types
```
Add a new building block with `npx shadcn@latest add <name>` (for example `dialog`).

## Demo logins
All demo accounts use the password `demo1234`. The login page has one-click buttons for them.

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
- Not built yet: reports with share links and signing (M7), trade quotes (M8), a People page for adding landlords and
  tradespeople (M6b). Tradespeople can sign in but have nothing to do until M8.
- No registration; only the demo accounts exist.
- A completed inspection can't be reopened, and a deleted finding can't be restored.
- Runs locally only; deployment is M9.
- The marketing page shows sample results and has no real customers, reviews or prices.
