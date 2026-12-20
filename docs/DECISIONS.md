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
