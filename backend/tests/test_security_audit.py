"""Regression tests for the 2026-10-17 audit: JWT secret, password-reset token
leak, self-service role escalation, and non-ASCII report filenames."""

from app.core.config import DEFAULT_SECRET_KEY, settings


def _login(client, email):
    res = client.post("/api/auth/login-json", json={"email": email, "password": "demo1234"})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_jwt_secret_is_not_the_published_default(client):
    assert settings.SECRET_KEY != DEFAULT_SECRET_KEY
    assert len(settings.SECRET_KEY) >= 32


def test_password_reset_request_does_not_return_the_token(client):
    for email in ("demo@talentos.ai", "nobody@talentos.ai"):
        res = client.post("/api/auth/password-reset/request", json={"email": email})
        assert res.status_code == 200
        # identical body for known and unknown emails: no token, no enumeration
        assert res.json() == {"ok": True}


def test_self_service_role_change_cannot_escalate(client):
    headers = _login(client, "recruiter@talentos.ai")
    original = client.get("/api/auth/me", headers=headers).json()["role"]
    # Hiring Manager adds approvals.decide, so it is an escalation for a
    # Recruiter too (stepping down is covered in test_rbac.py).
    for role in ("Administrator", "HR Director", "admin", "HR Manager", "Hiring Manager"):
        res = client.patch("/api/auth/me", json={"role": role}, headers=headers)
        assert res.status_code == 403, role
    assert client.get("/api/auth/me", headers=headers).json()["role"] == original


def test_candidate_report_with_non_ascii_name(client, auth):
    cand = client.get("/api/candidates", headers=auth).json()[-1]
    try:
        res = client.patch(f"/api/candidates/{cand['id']}",
                           json={"name": 'Zoë "Ł" Núñez 李'}, headers=auth)
        assert res.status_code == 200
        res = client.get(f"/api/reports/candidate/{cand['id']}", headers=auth)
        assert res.status_code == 200
        disposition = res.headers["content-disposition"]
        disposition.encode("ascii")  # header must survive any HTTP stack
        assert 'filename="candidate_zo__nez_.pdf"' in disposition
        assert "filename*=UTF-8''" in disposition
    finally:
        client.patch(f"/api/candidates/{cand['id']}", json={"name": cand["name"]}, headers=auth)
