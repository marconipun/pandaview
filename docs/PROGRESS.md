# Progress log

## Milestones
- [x] M0 — Repo, structure, docs
- [ ] M1 — Backend + frontend scaffolds running locally; auth with 3 demo roles
- [ ] M2 — Properties, rooms, inspections
- [ ] M3 — Media upload (photos/video) to storage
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
