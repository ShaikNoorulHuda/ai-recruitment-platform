# Changelog

All notable changes to TalentOS AI are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Security
- **The permission matrix is enforced.** `require_permission` existed but no
  product route used it, so any signed-in user (Read Only, Interviewer) could
  delete candidates and jobs, decide approvals, send emails and export
  reports by calling the API. Every `/api` route except sign-in, the caller's
  own profile and the platform metadata now carries a permission or admin
  guard; a test fails if a new route is added without one.
- Self-service role changes can no longer add permissions: "HR Manager" maps
  to HR Director, so any user could give themselves delete and approval
  rights, and Recruiter → Hiring Manager allowed approving one's own request.
  Stepping down still works.
- Saving an OpenAI key on the Settings page applies it to the whole server; it
  now requires `settings.workspace` (Administrators).
- Comments can be deleted only by their author or a user with
  `comments.delete` (HR Director, Administrator).

### Added
- Permissions `tasks.read`, `tasks.write` (dashboard to-dos; not Read Only) and
  `comments.delete` (HR Director). `tests/test_rbac.py` (9 tests).

## [3.0.0] — 2026-07-13 · Platform release

One codebase now serves **TalentOS Lite, Pro, and Enterprise**, selected by
configuration. No features were removed; every v1/v2 API and page is intact.

### Added

**Feature flag & tier framework** (`app/platform/features.py`)
- Registry declaring every feature's minimum tier (lite/pro/enterprise) and
  release channel (ga/internal_beta/experimental).
- Server-side enforcement via path-mapped middleware (403 +
  `feature_not_in_plan` + `X-Feature-Gate`); `require_feature` dependency.
- `GET /api/platform/features`; runtime tier switch `POST /api/platform/tier`
  (admin, audited, persisted on the tenant). Default tier **enterprise** —
  existing deployments unaffected.
- Frontend: `FeaturesProvider` / `useFeature` / `<FeatureGate>`; sidebar,
  copilot, and command palette auto-hide outside the active tier.

**RBAC** (`app/platform/permissions.py`)
- Six canonical roles (Administrator, HR Director, Recruiter, Hiring Manager,
  Interviewer, Read Only) with a granular permission catalogue,
  `require_permission` dependency, legacy role mapping (no data migration),
  and `GET /api/platform/permissions` introspection.

**AI provider abstraction** (`app/services/ai/providers.py`)
- OpenAI, Anthropic, Google Gemini, Azure OpenAI, Ollama (fully offline local
  models), and Local providers behind one interface; switch with
  `AI_PROVIDER`. Business logic vendor-free; deterministic fallback preserved
  end-to-end.

**Plugin architecture** (`app/platform/plugins.py`, `app/plugins/`)
- Auto-discovered drop-in integrations with lifecycle hooks and a recruiting
  event bus; failures isolated. Slack reference plugin.
  `GET/POST /api/platform/plugins` (toggle admin-only, audited).

**Multi-tenancy preparation**
- `tenants` table (per-company tier, branding, settings); indexed `tenant_id`
  (default 1) added in place to all 17 core tables; default tenant seeded.

**Observability**
- Request IDs on every response (`X-Request-ID`, inbound honoured), structured
  access logs (`LOG_JSON=1` for JSON lines), in-process metrics at
  `GET /api/platform/metrics`, deep health check (DB, version, tier).

**Background jobs** (`app/core/tasks.py`)
- Queue-shaped `submit()` API on a worker pool; job status at
  `GET /api/platform/jobs` (admin).

**API standardization**
- Additive error envelope: classic `detail` preserved, machine-readable
  `error` object (code, message, request_id) added; consistent validation
  error shape.

**Database**
- Idempotent startup indexes on hot paths (applications by candidate/job/
  stage, interviews, emails, pool members, comments, documents).

**Documentation** (docs/)
- ARCHITECTURE, MODULE_GUIDE, PLUGIN_GUIDE, FEATURE_FLAGS, PERMISSIONS,
  DATABASE, API, DEPLOYMENT, SECURITY, CONTRIBUTING, ROADMAP.

**Quality**
- `tests/test_platform.py` (23 tests): tier gating end-to-end, RBAC matrix,
  plugin lifecycle/isolation, provider factory, tenancy columns, tracing,
  metrics, background jobs, error envelopes. Suite total: 60 tests.

### Changed
- App version 3.0.0. AI vendor calls routed through the provider layer
  (`openai_text` / `_openai_json` kept as stable shims).

### Compatibility
- **No breaking changes.** Default configuration (enterprise tier, ga channel,
  OpenAI provider) reproduces v2.0 behaviour exactly.

## [2.0.0] — 2026-07-13

### Added

**Collaboration**
- Comments with @mentions on candidates, jobs, and applications
  (`GET/POST/DELETE /api/comments`).
- Approval workflow for candidates and offers with decision notes; approving an
  offer moves the application to the Offer stage
  (`GET/POST /api/approvals`, `POST /api/approvals/{id}/decide`).

**Email automation** (`/emails`)
- Template library with placeholder rendering, draft → edit → send flow
  (sent emails immutable), and filterable history.
- API: `GET /api/email-templates`, `POST /api/emails/compose`,
  `PATCH /api/emails/{id}`, `POST /api/emails/{id}/send`, `GET /api/emails`.

**Talent pools** (`/pools`)
- Skill-tagged pools with members, AI skill-overlap recommendations, and CSV
  export. API under `/api/pools`.

**Document center** (`/documents`)
- Offer letters, contracts, and reports with version history, filters, and
  download. API under `/api/documents`.

**Admin panel** (`/admin`, admin-only)
- User management with self-demotion/self-deactivation guards, audit log, and
  workspace usage stats. API under `/api/admin`.

**Executive analytics** (`/analytics`)
- KPI board (time-to-hire, time-to-fill, offer acceptance, interview
  conversion), funnel, sources, departments, locations, language diversity,
  top skills, with department/location filters.
  API: `GET /api/analytics/executive`.

**AI features**
- Match breakdown per application: `GET /api/applications/{id}/match-breakdown`.
- Interview AI summary with hiring recommendation:
  `POST /api/interviews/{id}/ai-summary`, surfaced as an *AI Summary* card on
  the interview page.
- Copilot workspace (`/copilot`) with a live daily context snapshot:
  `GET /api/copilot/context`.

**Global search / command palette**
- `GET /api/search` across candidates, jobs, pools, and documents; ⌘K palette.

**Interviews page**
- Per-day filter chips and inline AI summary card.

**Platform**
- Sliding-window rate limiting (login 10/min, password reset 5/5min,
  600/min global). In-place SQLite migrations for `users.is_admin/active/
  department` and `notifications.priority`. Seed v2 adds an admin flag, three
  demo users, templates, 50+ jobs, pools, and documents.

**Quality**
- `backend/tests/test_v2.py` (20 tests) covering every v2 module, admin
  guards, and auth. Feature documentation in `docs/V2.md`.

### Fixed
- Document and pool-export downloads no longer crash on names containing
  non-latin-1 characters (e.g. em dashes) — filenames are ASCII-sanitized.

### Compatibility
- **No breaking changes.** All v1.x endpoints, schemas, and pages untouched;
  every v2.0 API is additive.

## [1.1.0] — 2026-07-12

### Added

**AI Candidate Comparison** (`/compare`)
- Compare 2–5 candidates side-by-side: experience, skills, education, certifications,
  projects, AI match score, strengths, weaknesses, missing skills, recommended salary
  band, and a hiring recommendation per candidate.
- Optional comparison against a specific job (uses the job's required skills and
  seniority for scoring); AI verdict summary explains who leads and why.
- API: `POST /api/candidates/compare`.

**AI Resume Insights** (candidate profile → *AI Insights* tab)
- Executive summary, career timeline, promotion pattern, capability scores
  (leadership / technical / communication / learning potential / career stability),
  red flags, and a growth prediction — generated per candidate.
- API: `GET /api/candidates/{id}/insights`.

**Recruiter Copilot**
- The AI chat panel now remembers its open state across pages and sessions.
- New grounded intents: offer letters, follow-up detection ("which candidates need
  follow-up?"), skill-gap analysis ("find missing skills for …"), job summaries,
  and looser job-title matching ("who is my strongest Data Engineer?").

**Candidate Timeline** (candidate profile → *Journey* tab)
- Recruitment journey with timestamps: Application Submitted, Resume Parsed,
  Screening, Interview, Offer, Rejected — colour-coded per stage.
- API: `GET /api/candidates/{id}/timeline`.

**Smart Notifications**
- Notification center (bell icon in the topbar) with unread badge, mark-as-read,
  and mark-all-read. Notifications are derived automatically from live data:
  new candidates, interviews within 48 h, offer-stage candidates, candidates
  inactive for 14+ days, and completed interview feedback.
- API: `GET /api/notifications`, `POST /api/notifications/{id}/read`,
  `POST /api/notifications/read-all`. New `notifications` table.

**Dashboard improvements**
- Weekly hiring metrics (applications, interviews, offers, week-over-week),
  average time-to-hire, an AI recommendation card with a one-click action,
  recent candidate and job activity, and quick actions.
- API: `GET /api/dashboard/extras` (additive; `GET /api/dashboard` unchanged).

**Candidate Tags**
- Custom tags on candidates (High Priority, Graduate, Urgent, Visa Required,
  Remote, Excellent Communication, Python Expert, Data Engineer). Editable on
  the profile, shown on candidate cards, stored per candidate.
- API: `tags` field added to `GET/PATCH /api/candidates/*` (backwards compatible).

**Bulk Actions** (candidates page)
- Multi-select candidates, then: Reject, Move stage, Email drafts (invitation /
  rejection / offer, copy-to-clipboard), Export CSV, Delete (with confirmation).
- API: `POST /api/candidates/bulk`.

**Advanced natural-language search** (candidates page)
- "AI Search" understands queries like *"senior Python engineers in Berlin"*,
  *"candidates with SQL and Spark"*, *"graduates with SQL"* — parsed into skill,
  location, seniority and experience filters, shown as removable chips.
- API: `POST /api/candidates/search`.

**PDF report exports**
- Downloadable PDF reports: candidate summary, job summary, hiring pipeline,
  interview report, analytics dashboard. Export buttons on the candidate
  profile, job details, and analytics pages.
- API: `GET /api/reports/{candidate/{id} | job/{id} | pipeline | interviews | analytics}`.

**Quality**
- Backend test suite (`backend/tests/`, 17 tests) covering every new endpoint.
- Feature documentation in `docs/V1.1.md`.

### Changed
- FastAPI app version bumped to 1.1.0.
- Startup performs a lightweight SQLite migration (adds `candidates.tags` when
  missing) so existing databases upgrade in place.
- Accessibility: aria labels on all new interactive controls; notification
  panel closes on Escape/outside click; comparison table uses proper table
  header semantics.

### Compatibility
- **No breaking changes.** All v1.0 endpoints, schemas, and pages are untouched;
  every v1.1 API is additive.

## [1.0.0] — 2026-07-11

Initial release: authentication, dashboard, jobs + AI job description writer,
candidates with CV parsing, AI ranking, kanban pipeline, interview toolkit,
analytics, AI recruiter chat, settings, marketing landing page.
