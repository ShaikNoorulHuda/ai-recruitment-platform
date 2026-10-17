# Permissions (RBAC)

Source of truth: `backend/app/platform/permissions.py`.

## Roles

| Canonical role | Intended user |
|---|---|
| Administrator | Platform owner; everything (also anyone with `is_admin`) |
| HR Director | Runs recruiting: all recruiter powers + deletion, approvals, executive analytics, audit access |
| Recruiter | Day-to-day sourcing and pipeline work (default) |
| Hiring Manager | Reviews candidates, decides approvals, interviews |
| Interviewer | Sees assigned candidates, writes interview feedback |
| Read Only | Dashboards and lists, no writes |

### Legacy compatibility

`User.role` is free text historically. `canonical_role()` normalizes:
`HR Manager → HR Director`, `Viewer → Read Only`, etc.; unknown strings map to
**Recruiter** (the historical behaviour — every authenticated user could
recruit), and `is_admin=True` always yields Administrator. No data migration
required.

## Permission catalogue

Granular strings, `domain.action`:

`jobs.read/write/delete` · `candidates.read/write/bulk/delete` ·
`interviews.read/write` · `pools.read/write` · `emails.read/send` ·
`comments.read/write` · `approvals.read/request/decide` ·
`analytics.read/executive` · `documents.read` · `notifications.read` ·
`reports.export` · `ai.use` · `audit.read` · `admin.users/usage` ·
`settings.workspace` · `platform.tier/plugins`

## Enforcement

```python
from app.platform.permissions import require_permission

@router.post("/jobs", dependencies=[Depends(require_permission("jobs.write"))])
```

Existing guards remain valid: `require_admin` (admin panel, platform
management) and `require_role(...)`. New and refactored endpoints should
prefer `require_permission`.

## Introspection

`GET /api/platform/permissions` returns the caller's canonical role, their
permission set, and the full role→permission matrix — the UI uses this to hide
controls the user cannot invoke.
