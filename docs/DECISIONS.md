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
