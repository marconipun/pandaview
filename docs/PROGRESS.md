# Progress log

## Milestones
- [x] M0 — Repo, structure, docs
- [x] M1 — Backend + frontend scaffolds running locally; auth with 3 demo roles
- [x] M2 — Properties, rooms, inspections
- [x] M3 — Media upload (photos/video) to storage
- [x] M4 — Processing jobs + mock analysis + room allocation with confidence
- [x] M5 — Allocation correction UI
- [x] M6 — Findings review: edit / add / delete
- [x] M6b — People: manager invites/creates landlord and tradesperson accounts and links landlords (D-015, D-023)
- [x] M7 — Report: print/PDF, share link, acknowledge/sign, revoke
- [x] M8 — Trade quotes: request, submit (≥2 trades), compare, contact, accept
- [x] M9 — Mobile polish, tests, CI, deployment (deployment brought forward, D-020)
- [x] M10 — Bonus: real AI with Gemini, the mock as fallback (D-024)
- [x] M11 — README, final plan, walkthrough videos

**Optional, only if the CEO accepts it (not part of the MVP):**
- [ ] M12 — Tenant portal and connected repair journey, using the AI memory layer (see PLAN, "Optional upgrade")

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
- Decision D-015: managers manage their own landlords and tradespeople (People page, M6b); no platform admin.
- M4 finished — analysis jobs, room sorting and draft findings (mock AI):
  - Backend: migration 0005 adds `analysis_jobs`, `findings`, `analysis_cache`, and room source/confidence, frame
    links and timestamps on `media`. Starting an analysis queues a job (manager only; not on completed inspections;
    one at a time); a worker thread runs it and records step and progress. Videos are split into frames every 2.5 s
    with near-duplicates dropped; photos and frames are sorted into rooms with a confidence; findings are drafted with
    their evidence and video timestamp. Only new evidence is processed on a re-run; the manager's room choice is never
    overwritten; answers are validated and cached; failures show a reason and can be retried (D-016).
  - 15 new tests (97 total): frame timestamps and duplicate dropping, mock room matching and confidence, findings
    contract, the full run through the API, re-runs and cache, failure and retry, invalid provider output,
    permissions, manager corrections, video deletion removing frames, dashboard count, seeded demo analysis.
  - Frontend: analysis panel on the inspection page (queued/processing with steps and progress, ready with a summary,
    failed with Retry; polls while running), confidence on each room tag (amber below 60%), video frames shown after
    their video with a timestamp, a "Whole property" group, and a Findings section grouped by room with severity,
    action and a thumbnail that opens the evidence (marked "AI draft · needs your review"). The dashboard counts open
    findings.
  - Demo data: the seed analyses the Flat 4 check-in, so it opens with frames sorted into rooms and six draft findings.
  - Checked in the browser on desktop and phone, including a live run and a re-run with new files.

### 2026-12-21
- Landlord fix: until the manager completes an inspection, the server gives landlords no findings, job summary, video
  frames or AI room guesses (before this they could read unreviewed drafts). An inspection can't be completed while an
  analysis is running.
- M5 finished — room correction, on the existing inspection page: pictures the AI is unsure about (under 60%) come first
  with a "Check first" filter; "Select" lets the manager move several pictures to a room or confirm them in one go
  (`POST /inspections/{id}/media/rooms`). Corrections survive re-runs.
- M6 finished — findings review: the manager edits (room, item, condition, severity, action, evidence), adds and deletes
  findings until the inspection is completed (`routers/findings.py`). Each finding shows whether it is an AI draft, edited
  or added by the manager (D-017).
- 15 more backend tests (112 total). Checked in the browser on desktop and phone.
- A simpler three-step UI was tried and set aside by the product owner; the earlier UI stays.
- Marketing page for the startup (`LandingPage.tsx`, words in `components/marketing/content.ts`): visitors see it at `/`,
  signed-in users get their dashboard there. It has a clickable sample inspection with made-up results, how it works,
  roles, questions and a Log in button. Features that aren't built yet say "Coming soon". No registration yet: managers
  add their own people (D-015, D-018).
- Dashboard: "Coming next" no longer lists uploads and findings review, which are built.
- Real PandaView logo (redrawn as a vector) in the header, login page, marketing page and browser tab; theme changed from
  green and black to the logo's lime and navy, with a darker lime for text on white (D-019).
- "Join the early pilot" section on the marketing page, using the form link from the company's LinkedIn post.
- Suggested upgrade (tenant portal and connected repair journey) written up in the README and added as optional task M12.
- README limitations written; PLAN and DECISIONS brought up to date.

### 2026-12-22
- Online demo: website on Vercel, API on Render, database and files on Supabase (D-020, `docs/DEPLOY.md`).
- Fix: migration 0005 now creates its `room_source` type on Postgres before using it.

### 2026-12-24
- M7 finished — reports (D-021):
  - On a completed inspection the manager presses **Create report**. The report is a frozen copy: property, people,
    dates, a severity summary, each room's findings with their evidence and up to six room photos. Later changes to the
    property don't alter it.
  - Report page (`/reports/:id`) for the manager and that property's landlord; tradespeople can't open it.
    **Print / Save as PDF** uses the browser's print window with an A4 print layout (no menus or buttons).
  - Share links: the manager makes a private, read-only link (`/r/<token>`) valid for 7, 30 or 90 days, with an optional
    label. Only a hash of the token is stored, so the full link is shown once. The list shows active, expired or revoked,
    how often and when it was last opened, and signatures. **Revoke** stops a link at once; signatures stay.
  - Acknowledge: the person with the link, or the landlord in the app, ticks "I have read this report", types their name
    and can draw a signature. The report then lists who acknowledged it and when.
  - Landlord dashboard: "Reports to sign" counts their unsigned reports, and a Reports list shows "To sign" or "Signed".
  - 9 more backend tests (130 total): access, wrong, expired and revoked links, hashed tokens, signing, signature
    images, frozen copy, clean-up when a property is deleted.
  - Checked in the browser on desktop and phone: create, share, open without signing in, sign, revoke, landlord
    signing, and the printed PDF.

- M8 finished — trade quotes (D-013, D-022):
  - On a completed inspection each finding shows its repair status. The manager presses **Request quotes**, picks
    tradespeople and adds an optional note and "needed by" date; more can be invited later.
  - Tradesperson: a "Jobs to quote" list and dashboard counts. A job shows only that issue with its evidence photo,
    the note and the manager's contact details. They send, change or withdraw a price (£), days, earliest start and a
    message, and never see other quotes. The full address appears once their quote is accepted.
  - Compare (`/quotes/:id`): quotes side by side, cheapest first, with tap-to-call and email. The manager can mark one
    "Recommended" and message each tradesperson privately (the landlord can read the threads).
  - Accept: the manager or the property's landlord; the first acceptance wins (claimed in one database statement), the
    others are declined, who and when is recorded, and the finding moves to "quote accepted". The manager then marks it
    resolved.
  - Dashboards: "Quotes waiting" (manager), "Quotes to review" (landlord), "New requests" and "Quotes sent" (trade).
    The "Coming next" cards are gone: every planned tool is built.
  - Demo data: the Flat 4 check-in gets a smoke alarm request with two quotes (`seed_demo_quotes`).
  - 8 more backend tests plus the seed check (138 total). Checked in the browser on desktop and phone as all four
    demo users.

- M9 finished — CI and phone polish:
  - CI on GitHub (`.github/workflows/ci.yml`) on every push and pull request: the server tests; every migration on a
    real Postgres 16, with the demo data loaded, then down to nothing and up again (the kind of problem that once
    broke Render); and the website lint and production build.
  - Phone sweep: every page opened at 375 px as each role (22 page views). Nothing ran off the side, but many
    buttons and links were 20–28 px high. Now, on phones only, buttons, fields, dropdowns, the top menu, back links,
    menu items and room filters are at least 36–40 px; the four small room buttons on a property became one "⋯"
    menu. Phone minimums use `max-sm:min-h-*`, so a page's own bigger buttons are never shrunk.
  - Desktop unchanged: the size of all 147 buttons and links on six pages was measured before and after, identical.
  - Also checked at phone size: the request-quotes dialog, the public report page and signing.

- M6b finished — People page (D-015, D-023):
  - Managers have a **People** page (top menu) listing their own landlords and tradespeople: status (invited, active,
    paused), contact, trade, which of their properties a landlord is linked to, and a private note only they see.
  - **Add person:** role, name, email, phone, trade and a note. PandaView creates the account and shows a one-time
    sign-in link (copy, or the phone's share sheet). The person opens it, chooses a password and is signed in; the
    link then stops working. Links last 7 days; a new one cancels the old. Nothing is emailed.
  - An email that already has a landlord or tradesperson account is linked, not duplicated; a manager's email or a
    different role is refused.
  - Three safety rules: once someone has set a password, no new link can be made and only they change their name,
    email and phone (the manager keeps only the note); pausing affects only that manager (hidden from their lists,
    and the tradesperson loses that manager's jobs until resumed); a landlord linked to a property can't be paused or
    removed until unlinked.
  - Property landlord and quote tradespeople pickers list only the manager's own active people, with a link to the
    People page when empty. The server checks the same on save.
  - Migration 0008 adds `manager_people`, `invites`, `users.created_by` and `users.activated_at`, and links existing
    managers to existing landlords and tradespeople so the demo keeps working.
  - 9 more backend tests (147 total). Checked in the browser: added a tradesperson, opened the link at phone size,
    set a password and reached their dashboard; sent them a job, paused them (job gone, out of the picker), resumed;
    the landlord's menu shows pause and remove locked while linked.

- M10 finished — real AI with Gemini (D-024):
  - `GeminiProvider` behind the same `AnalysisProvider` contract. Model `gemini-3.5-flash-lite` (Google's current free
    Flash-Lite; `gemini-2.5-flash` was retired on 1 December 2026). One request per picture gives the room, confidence
    and up to 4 issues; the issues are reused when the picture stays in a room of that type.
  - `FallbackProvider`: the mock answers when the free limit is reached (until it resets) or when Gemini fails for a
    picture. The job records `gemini`, `mock` or `gemini+mock`, and the summary says which AI did the work.
  - The demo seed always uses the mock, so the demo data and its sample quotes stay the same.
  - The key lives in `backend/.env` (ignored by git) locally and in Render's Environment online; tests always use the
    mock and a fake Gemini, so they never spend the quota.
  - 8 more backend tests (155 total). Tried with a real key on a new Flat 4 inspection (4 photos and the walkthrough
    video): all 10 pictures in the right rooms in 39 seconds, no findings drafted (the demo pictures show no damage).

- CTO role (beyond the brief, D-025):
  - New `cto` role and demo login (Cleo CTO, cto@pandaview.demo). Company dashboard: tiles, inspections per month,
    stage, severity, repairs, common issues, quotes, people, AI usage, and a table per manager.
  - Read-only access to every property, inspection (with AI drafts), report and quote; all changes stay manager-only.
  - Accounts page: everyone in the company; suspend or reactivate (signs them out at once), add managers with a
    one-time sign-in link. CTOs and demo accounts can't be suspended; the public demo CTO sees the demo company only
    and its account buttons are disabled.
  - Migration 0009 (role and `suspended_at`). 6 more backend tests (162 total). Checked in the browser as the demo
    CTO and a local test CTO: dashboard, read-only inspection, suspend and reactivate, add a manager, phone size.
- Walkthrough script updated for Gemini and the People page; the owner's test pictures saved outside the repo for
  the video.

### 26 December 2026: M11 done
- Live demo reset to the original demo data before recording (both demo properties deleted, then re-created by the
  seed on a Render redeploy).
- Videos recorded by the owner: quick demo https://youtu.be/TEOw7FD3J0w (3:32) and full demo
  https://youtu.be/d2pZoxB2RoA (8:23, suggested watching), linked from the README and the one-page plan.
- One-page plan: demo logins, checks, People and CTO, mobile, newer tables, permissions and security. Landing page
  FAQ says the demo uses real AI and asks for test photos only.

**Next steps**
1. Send everything together: one-page plan, demo link and logins, repository, README and the videos.
