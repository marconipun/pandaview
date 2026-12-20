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
