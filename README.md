# PandaView

AI-assisted property inspections: upload a walkthrough video or room photos, have the evidence
allocated to rooms and findings drafted, review everything, then share a signable report and
request trade quotes.

> Status: early development. See [docs/PROGRESS.md](docs/PROGRESS.md).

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

Uploaded files are kept in `backend/media/` (git-ignored). Video checks use the ffmpeg that comes with the
`imageio-ffmpeg` package, so nothing else needs installing. Demo photos are CC0; see `backend/app/demo_assets/CREDITS.md`.

**Tests:** `cd backend && pytest` · **Frontend build check:** `cd frontend && npm run build`

## Frontend structure
UI is built from components (see D-008):
```
src/components/ui/         shadcn/ui building blocks (Button, Card, Input…), our own editable files
src/components/<feature>/  feature components built from the blocks (auth/, layout/, dashboard/)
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
_To be written._

## Limitations and next steps
_To be written._
