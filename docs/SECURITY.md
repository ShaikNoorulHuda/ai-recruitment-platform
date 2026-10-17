# Security

## Authentication
- **Access tokens**: HS256 JWT signed with `SECRET_KEY`. If `.env` does not set
  one, a random per-install key is generated into `backend/.secret_key` (the
  published default is never used to sign). Expiry `ACCESS_TOKEN_EXPIRE_MINUTES` (default 24 h — shorten in
  production; refresh flow makes that painless).
- **Refresh tokens**: opaque 48-byte tokens stored server-side
  (`refresh_tokens` table), 14-day expiry, **rotated on every use** and the
  old token revoked (`POST /api/auth/refresh`). Deactivated users cannot
  refresh.
- **Passwords**: bcrypt; minimum 8 chars on create/reset.
- **Password reset**: token flow with an identical response for known and
  unknown emails (anti-enumeration). With no SMTP in the demo build, the token
  is written to the backend's log, never to the HTTP response — wire SMTP
  before production.

## Authorization
- Every product endpoint requires a valid user (`get_current_user`); the v2
  router enforces it router-wide.
- RBAC: `require_admin` guards the admin and platform-management routes.
  `require_permission` (see PERMISSIONS.md) exists but is **not yet applied to
  product routes** — today the permission matrix only drives what the UI shows,
  so any signed-in user can call write/delete endpoints directly. Users may
  pick only Recruiter / HR Manager / Hiring Manager for themselves; other roles
  are admin-assigned. Self-demotion/self-deactivation guards on admin user
  management.
- Subscription tier enforced server-side by the feature-gate middleware —
  hiding UI is never the only control.

## Input/output
- Pydantic validates every request body; SQLAlchemy parameterizes every query
  (no string SQL with user input).
- React escapes output by default; no `dangerouslySetInnerHTML` in the app.
- Download filenames are ASCII-sanitized (header injection / latin-1 safety).
- Uploads are parsed, never executed, and stored under `UPLOAD_DIR`.

## Rate limiting
Sliding window per client IP: login 10/min, password reset 5/5 min, 600/min
global. In-process; use a shared store (Redis) when running multiple nodes.

## Audit
`audit_logs` records login, password reset, comments, approvals, email sends,
pool changes, admin user changes, tier changes, and plugin toggles — with
actor email and timestamp. Admins read it at `/api/admin/audit-logs`.

## Secrets
All secrets come from environment variables / `.env` (never committed):
`SECRET_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`,
`AZURE_OPENAI_*`, `SLACK_WEBHOOK_URL`. A user-scoped OpenAI key can be stored
per account; treat the DB file's permissions accordingly.

## Production checklist
- [ ] Set a strong random `SECRET_KEY` in the environment (shared by all nodes)
- [ ] Apply `require_permission` to product write/delete routes
- [ ] Shorten access-token expiry (e.g. 30 min) and rely on refresh rotation
- [ ] Serve exclusively over TLS; restrict CORS `allow_origins` to real hosts
- [ ] Wire SMTP for password reset (tokens currently go to the server log)
- [ ] Move rate limiting + metrics to shared storage if multi-node
- [ ] Back up `talentos.db` (or move to managed PostgreSQL)
