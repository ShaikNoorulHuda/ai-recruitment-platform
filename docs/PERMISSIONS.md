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
`comments.read/write/delete` · `approvals.read/request/decide` ·
`analytics.read/executive` · `documents.read` · `notifications.read` ·
`tasks.read/write` · `reports.export` · `ai.use` · `audit.read` ·
`admin.users/usage` · `settings.workspace` · `platform.tier/plugins`

## Enforcement

Every `/api` route carries a guard:

```python
from app.platform.permissions import require_permission

@router.post("/jobs", dependencies=[Depends(require_permission("jobs.write"))])
```

`require_admin` stays on the admin panel and platform management. Only sign-in,
password reset, `/api/auth/me` and the platform metadata (`features`,
`permissions`, `plugins`) are open to any signed-in user;
`tests/test_rbac.py::test_every_product_route_is_permission_checked` fails when
a new route has no guard.

Checks inside a route, where one permission is not enough:

- `POST /api/candidates/bulk` with `action: delete` also needs `candidates.delete`.
- `DELETE /api/comments/{id}`: the comment's author, or `comments.delete`.
- `PATCH /api/auth/me`: a new role must be in the self-service list *and* grant
  nothing the user lacks (Recruiter → Hiring Manager is refused: it adds
  `approvals.decide`); `openai_api_key` needs `settings.workspace` because the
  key is applied to the whole server.

## Introspection

`GET /api/platform/permissions` returns the caller's canonical role, their
permission set, and the full role→permission matrix. The frontend does not
read it yet, so a control the user may not use is still shown and its request
returns 403 with `Requires permission: <name>`, which most pages show as an
error toast.
