# Progress log

## Milestones
- [x] M0 — Repo, structure, docs
- [x] M1 — Backend + frontend scaffolds running locally; auth with 3 demo roles
- [x] M2 — Properties, rooms, inspections
- [x] M3 — Media upload (photos/video) to storage
- [ ] M4 — Processing jobs + mock analysis + room allocation with confidence
- [ ] M5 — Allocation correction UI
- [ ] M6 — Findings review: edit / add / delete
- [ ] M7 — Report: print/PDF, share link, acknowledge/sign, revoke
- [ ] M8 — Trade quotes: request, submit (≥2 trades), compare, contact, accept
- [ ] M9 — Mobile polish, tests, CI, deployment
- [ ] M10 — Bonus: Gemini + Groq providers
- [ ] M11 — README, final plan, 3-minute walkthrough video

## Log

### 2026-12-20
- Read the brief and agreed the stack, roles and build order.
- Created the repository structure, `.gitignore`, env examples and docs.
- Pushed to a private GitHub repo.
- Added local Claude Code guardrails: approval is required before file changes and destructive git commands. The settings file is git-ignored.
- Decided the AI memory layer (D-007) to cut token usage; the interface and tables are planned for M4.
- M1 done:
  - Backend: FastAPI app, settings from `.env`, SQLAlchemy + Alembic (first migration: `users`), bcrypt password hashes,
    JWT login, `/auth/me`, a `require_roles` dependency for role checks, and a seed script with 4 demo users
    (manager, landlord, two tradespeople).
  - 13 pytest tests: login per role, wrong password / unknown email give the same error, token required, role check allows and blocks.
  - Frontend: Vite + React + TypeScript + Tailwind, shadcn/ui components (D-008), login page with demo-account buttons,
    auth context that restores the session on reload, protected routes, and a placeholder dashboard per role.
  - Checked in the browser: login per role, wrong password message, reload keeps you signed in, sign-out, mobile layout.
  - Decided SQLite for local development, Postgres when deployed (D-009).
- Redesigned the UI in a green, white and black theme: colour and font tokens in `frontend/src/index.css`
  (brand green, near-black "ink", off-white), Plus Jakarta Sans headings, a panda-in-a-house logo, a split login page
  with a black brand panel and one-click demo-account cards, a black top bar with a user menu, and stat tiles and
  feature cards on each role's dashboard. Checked on desktop and phone widths.
- M2 done:
  - Backend: `properties`, `rooms` and `inspections` tables (migration 0002). API for properties (create with starter rooms,
    edit, link/unlink a landlord, delete), rooms (add, rename, change type, reorder, delete) and inspections (start as
    check-in / check-out / mid-term / general; status draft → in progress → in review → completed, review can go back to
    in progress, completed is final; only drafts can be deleted). `/dashboard/stats` gives live counts.
  - Ownership rules in one place (`app/access.py`): managers own their properties, landlords read linked ones, trades have
    no access, and records you may not see return 404 (D-010).
  - Demo data: the demo manager gets 2 sample properties; one is linked to the demo landlord and has a completed check-in.
  - 47 pytest tests (34 new), covering ownership between two managers, landlord read-only access, trades blocked,
    room order, status rules and dashboard counts. Each test request now uses its own database session, as in production.
  - Frontend: Properties page (cards, add-property dialog), property page (rooms with inline edit / reorder / delete,
    inspections list, edit and delete property), start-inspection dialog, inspection page (status stepper, status buttons,
    rooms, upload placeholder for M3), top-bar navigation, live dashboard counts and recent properties. Server data goes
    through React Query hooks (D-011); toasts confirm changes.
  - Checked in the browser as manager (add property, add/reorder rooms, start and progress an inspection, delete property)
    and as landlord on a phone (read-only, unlinked property shows Not found).
  - Fixed a text-encoding slip from M1 in README.md and DECISIONS.md (a few dashes and dots were saved in the wrong encoding).
- M3 started — property and room reference photos:
  - Backend: `photos` table (migration 0003), upload of up to 20 photos at once (all-or-nothing), JPEG re-encoding with
    thumbnails and EXIF/GPS removal, cover photo, delete (files removed too, also when a property is deleted), and
    short-lived signed media links (D-012). Same ownership rules as properties.
  - 20 new tests (67 total): resizing, metadata removal, non-images and oversize files rejected, cover, file clean-up,
    permissions, signature tampering, expiry and path traversal.
  - Frontend: photos can be added when creating a property; property page shows the cover as a banner, a photo gallery
    with a full-size viewer (make cover, delete) and an uploader (drag and drop, or camera/gallery on phones); each room
    has its own photos (thumbnail on the row, room photo dialog); property cards show the cover photo.
  - Demo data: the seed script now adds 10 real sample photos (CC0, from Unsplash via Wikimedia Commons, credits in
    `backend/app/demo_assets/CREDITS.md`) to the two demo properties: an exterior cover plus one photo per main room.
- Decision D-013: the manager or the linked landlord can accept a quote (first wins; recorded); applies in M8.
- M3 finished — inspection evidence (photos and walkthrough videos):
  - Backend: `media` table (migration 0004). Files are uploaded in 8 MB chunks (start → chunks → complete), so phones
    on slow connections show real progress and retry single chunks. Photos are re-encoded as before; videos are checked
    with the bundled ffmpeg (real MP4/MOV/WebM, at most 5 minutes and 400 MB), kept as uploaded, and get a poster frame.
    Files can be tagged with a room, deleted, and are locked once the inspection is completed. Signed links now support
    Range requests so videos can be seeked. Unfinished uploads are cleaned up. Limits are settings (D-014).
  - 14 new tests (82 total): photo and video upload, multi-chunk with a missing and a wrong-sized chunk, WebM without a
    duration header, the 5-minute limit, type and size limits, fake files, room tags, locking, who can see and upload,
    and file clean-up when evidence, an inspection or a property is deleted.
  - Frontend: Evidence section on the inspection page with an uploader (drag and drop, or camera/gallery on phones;
    optional room for the batch; per-file progress, cancel and retry; too-long or wrong files are caught before
    uploading), a grid filterable by room, and a viewer that plays videos and lets the manager change the room or delete.
    Room cards show how many files each room has. Landlords can view the evidence; it is read-only for them.
  - Demo data: the completed check-in at Flat 4 has a 25-second walkthrough video (made from the CC0 photos) and three
    room photos, ready for the analysis work in M4.
  - Checked in the browser as manager (desktop and phone) and as landlord.
