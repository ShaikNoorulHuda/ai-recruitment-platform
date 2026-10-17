"""Granular role-based access control.

Six canonical roles map to permission sets. Existing free-text `User.role`
values are normalized through LEGACY_ROLE_MAP so no data migration is needed
and every pre-platform account keeps working. `User.is_admin` always grants
Administrator regardless of the role string (matches existing behaviour of
`require_admin`).

Usage on an endpoint:

    @router.post("/jobs", dependencies=[Depends(require_permission("jobs.write"))])

The full matrix is exposed at GET /api/platform/permissions so the UI can
hide controls the current user cannot use.
"""

from fastapi import Depends, HTTPException

from app.core.security import get_current_user

# ---- canonical roles ----
ADMINISTRATOR = "Administrator"
HR_DIRECTOR = "HR Director"
RECRUITER = "Recruiter"
HIRING_MANAGER = "Hiring Manager"
INTERVIEWER = "Interviewer"
READ_ONLY = "Read Only"

ROLES = (ADMINISTRATOR, HR_DIRECTOR, RECRUITER, HIRING_MANAGER, INTERVIEWER, READ_ONLY)

# Existing role strings in the database → canonical roles
LEGACY_ROLE_MAP = {
    "hr manager": HR_DIRECTOR,
    "hr director": HR_DIRECTOR,
    "recruiter": RECRUITER,
    "senior recruiter": RECRUITER,
    "sourcer": RECRUITER,
    "hiring manager": HIRING_MANAGER,
    "interviewer": INTERVIEWER,
    "read only": READ_ONLY,
    "viewer": READ_ONLY,
    "administrator": ADMINISTRATOR,
    "admin": ADMINISTRATOR,
}

# ---- granular permissions ----
_READ = {
    "jobs.read", "candidates.read", "interviews.read", "analytics.read",
    "documents.read", "pools.read", "emails.read", "comments.read",
    "approvals.read", "notifications.read", "tasks.read",
}
_RECRUITER_WRITE = _READ | {
    "jobs.write", "candidates.write", "candidates.bulk", "interviews.write",
    "pools.write", "emails.send", "comments.write", "approvals.request",
    "reports.export", "ai.use", "tasks.write",
}
_HIRING_MANAGER = _READ | {
    "comments.write", "approvals.decide", "interviews.write", "ai.use", "tasks.write",
}
_INTERVIEWER = {
    "candidates.read", "interviews.read", "interviews.write",
    "comments.read", "comments.write", "notifications.read", "tasks.read", "tasks.write",
}
_HR_DIRECTOR = _RECRUITER_WRITE | {
    "candidates.delete", "jobs.delete", "approvals.decide",
    "analytics.executive", "audit.read", "comments.delete",
}
_ALL = _HR_DIRECTOR | {
    "admin.users", "admin.usage", "settings.workspace",
    "platform.tier", "platform.plugins",
}

ROLE_PERMISSIONS: dict[str, set[str]] = {
    ADMINISTRATOR: _ALL,
    HR_DIRECTOR: _HR_DIRECTOR,
    RECRUITER: _RECRUITER_WRITE,
    HIRING_MANAGER: _HIRING_MANAGER,
    INTERVIEWER: _INTERVIEWER,
    READ_ONLY: _READ,
}

ALL_PERMISSIONS = sorted(_ALL)


def _canonical(role: str) -> str:
    role = (role or "").strip()
    if role in ROLES:
        return role
    # Unknown legacy strings default to Recruiter — the historical behaviour
    # (every authenticated user could recruit).
    return LEGACY_ROLE_MAP.get(role.lower(), RECRUITER)


def canonical_role(user) -> str:
    if getattr(user, "is_admin", False):
        return ADMINISTRATOR
    return _canonical(getattr(user, "role", ""))


def permissions_for(user) -> set[str]:
    return ROLE_PERMISSIONS[canonical_role(user)]


def role_permissions(role: str) -> set[str]:
    """Permissions a (free-text) role string would grant a non-admin user."""
    return ROLE_PERMISSIONS[_canonical(role)]


def has_permission(user, permission: str) -> bool:
    return permission in permissions_for(user)


def require_permission(permission: str):
    """FastAPI dependency: 403 unless the current user holds the permission."""

    def dep(user=Depends(get_current_user)):
        if not has_permission(user, permission):
            raise HTTPException(403, f"Requires permission: {permission}")
        return user

    return dep
