"""RBAC is enforced on every product route, and no user can raise their own
permissions. A 404 for a missing id means the permission check passed; a 403
means it stopped the request before the lookup."""

import pytest
from fastapi.routing import APIRoute

from app.core.security import require_admin
from app.main import app

PASSWORD = "rbac-pass-1234"
MISSING = 999999


def _headers(client, auth, role):
    email = f"rbac-{role.lower().replace(' ', '-')}@talentos.ai"
    client.post("/api/admin/users", headers=auth, json={
        "email": email, "full_name": f"RBAC {role}", "password": PASSWORD, "role": role,
    })
    res = client.post("/api/auth/login-json", json={"email": email, "password": PASSWORD})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


@pytest.fixture(scope="module")
def as_role(client, auth):
    roles = ("Read Only", "Interviewer", "Hiring Manager", "Recruiter", "HR Director")
    return {role: _headers(client, auth, role) for role in roles}


def test_read_only_reads_but_never_writes(client, as_role):
    h = as_role["Read Only"]
    assert client.get("/api/jobs", headers=h).status_code == 200
    assert client.get("/api/candidates", headers=h).status_code == 200
    assert client.get("/api/dashboard", headers=h).status_code == 200
    assert client.post("/api/jobs", headers=h, json={"title": "Nope"}).status_code == 403
    assert client.delete(f"/api/candidates/{MISSING}", headers=h).status_code == 403
    assert client.patch(f"/api/applications/{MISSING}/stage", headers=h, json={"stage": "Offer"}).status_code == 403
    assert client.post(f"/api/approvals/{MISSING}/decide", headers=h, json={"status": "Approved"}).status_code == 403
    assert client.post(f"/api/emails/{MISSING}/send", headers=h).status_code == 403
    assert client.post("/api/tasks", headers=h, json={"title": "x"}).status_code == 403
    assert client.post("/api/chat", headers=h, json={"message": "hi"}).status_code == 403


def test_recruiter_works_the_pipeline_but_cannot_delete_or_approve(client, as_role):
    h = as_role["Recruiter"]
    assert client.post("/api/jobs/generate", headers=h, json={"prompt": " "}).status_code == 400
    assert client.patch(f"/api/candidates/{MISSING}", headers=h, json={"name": "x"}).status_code == 404
    assert client.delete(f"/api/jobs/{MISSING}", headers=h).status_code == 403
    assert client.delete(f"/api/candidates/{MISSING}", headers=h).status_code == 403
    assert client.post("/api/candidates/bulk", headers=h,
                       json={"candidate_ids": [MISSING], "action": "delete"}).status_code == 403
    assert client.post("/api/candidates/bulk", headers=h,
                       json={"candidate_ids": [MISSING], "action": "reject"}).status_code == 404
    assert client.post(f"/api/approvals/{MISSING}/decide", headers=h, json={"status": "Approved"}).status_code == 403
    assert client.get("/api/analytics/executive", headers=h).status_code == 403


def test_hiring_manager_decides_approvals_but_does_not_edit_jobs(client, as_role):
    h = as_role["Hiring Manager"]
    assert client.post(f"/api/approvals/{MISSING}/decide", headers=h, json={"status": "Approved"}).status_code == 404
    assert client.patch(f"/api/jobs/{MISSING}", headers=h, json={"title": "x"}).status_code == 403
    assert client.post(f"/api/emails/{MISSING}/send", headers=h).status_code == 403


def test_interviewer_only_sees_candidates_and_interviews(client, as_role):
    h = as_role["Interviewer"]
    assert client.get("/api/interviews", headers=h).status_code == 200
    assert client.patch(f"/api/interviews/{MISSING}", headers=h, json={"notes": "x"}).status_code == 404
    assert client.get("/api/jobs", headers=h).status_code == 403
    assert client.get("/api/dashboard", headers=h).status_code == 403
    assert client.get("/api/reports/pipeline", headers=h).status_code == 403


def test_hr_director_can_delete(client, as_role):
    h = as_role["HR Director"]
    assert client.delete(f"/api/candidates/{MISSING}", headers=h).status_code == 404
    assert client.delete(f"/api/jobs/{MISSING}", headers=h).status_code == 404
    assert client.get("/api/analytics/executive", headers=h).status_code == 200


def test_only_the_author_or_hr_director_deletes_a_comment(client, as_role):
    def comment(h):
        res = client.post("/api/comments", headers=h,
                          json={"entity_type": "candidate", "entity_id": 1, "body": "rbac test"})
        assert res.status_code == 200, res.text
        return res.json()["id"]

    mine = comment(as_role["Recruiter"])
    assert client.delete(f"/api/comments/{mine}", headers=as_role["Hiring Manager"]).status_code == 403
    assert client.delete(f"/api/comments/{mine}", headers=as_role["Recruiter"]).status_code == 200
    theirs = comment(as_role["Recruiter"])
    assert client.delete(f"/api/comments/{theirs}", headers=as_role["HR Director"]).status_code == 200


def test_self_service_role_change_never_adds_permissions(client, as_role):
    rec = as_role["Recruiter"]
    for role in ("Hiring Manager", "HR Manager", "HR Director", "Administrator"):
        assert client.patch("/api/auth/me", headers=rec, json={"role": role}).status_code == 403, role
    assert client.get("/api/auth/me", headers=rec).json()["role"] == "Recruiter"
    ro = as_role["Read Only"]
    assert client.patch("/api/auth/me", headers=ro, json={"role": "Recruiter"}).status_code == 403
    # stepping down is allowed
    hr = as_role["HR Director"]
    assert client.patch("/api/auth/me", headers=hr, json={"role": "Recruiter"}).status_code == 200
    assert client.patch("/api/auth/me", headers=hr, json={"role": "HR Manager"}).status_code == 403


def test_only_workspace_admins_change_the_shared_ai_key(client, as_role):
    rec = as_role["Recruiter"]
    res = client.patch("/api/auth/me", headers=rec, json={"full_name": "Changed", "openai_api_key": "sk-x"})
    assert res.status_code == 403
    assert client.get("/api/auth/me", headers=rec).json()["full_name"] != "Changed"  # nothing applied


# Routes any signed-in user may call: sign-in itself, the caller's own profile,
# and the read-only platform metadata the UI loads on every page.
OPEN_TO_ANY_USER = {
    "/api/auth/login", "/api/auth/login-json", "/api/auth/refresh",
    "/api/auth/password-reset/request", "/api/auth/password-reset/confirm", "/api/auth/me",
    "/api/platform/features", "/api/platform/permissions", "/api/platform/plugins",
    "/api/health",
}


def _guards(dependant) -> set[str]:
    found = set()
    for dep in dependant.dependencies:
        call = dep.call
        if call is require_admin:
            found.add("admin")
        elif getattr(call, "__qualname__", "").startswith("require_permission"):
            found.add("permission")
        found |= _guards(dep)
    return found


def _api_routes(routes):
    # FastAPI 0.139 keeps included routers nested instead of copying their routes up.
    for r in routes:
        if isinstance(r, APIRoute):
            yield r
        elif getattr(r, "original_router", None) is not None:
            yield from _api_routes(r.original_router.routes)


def test_every_product_route_is_permission_checked():
    routes = [r for r in _api_routes(app.routes) if r.path.startswith("/api")]
    assert len(routes) > 80  # the walk really reached the routers
    unguarded = [
        f"{sorted(r.methods)} {r.path}"
        for r in routes
        if r.path not in OPEN_TO_ANY_USER and not _guards(r.dependant)
    ]
    assert unguarded == []
