"""V2.0 endpoint tests: comments, approvals, email automation, talent pools,
documents, admin panel, executive analytics, match breakdown, interview AI
summary, global search, and copilot context."""


def _first_application_id(client, auth):
    apps = client.get("/api/applications", headers=auth).json()
    assert apps
    return apps[0]["id"]


# ---------- Module 9: comments ----------
def test_comment_create_list_delete(client, auth):
    res = client.post(
        "/api/comments",
        json={"entity_type": "candidate", "entity_id": 1, "body": "Strong profile @elena take a look"},
        headers=auth,
    )
    assert res.status_code == 200
    created = res.json()
    assert created["mentions"] == ["elena"]
    assert created["author_name"]

    res = client.get("/api/comments?entity_type=candidate&entity_id=1", headers=auth)
    assert res.status_code == 200
    assert any(c["id"] == created["id"] for c in res.json())

    res = client.delete(f"/api/comments/{created['id']}", headers=auth)
    assert res.status_code == 200 and res.json()["ok"]

    res = client.get("/api/comments?entity_type=candidate&entity_id=1", headers=auth)
    assert all(c["id"] != created["id"] for c in res.json())


def test_comment_invalid_entity_type(client, auth):
    res = client.post(
        "/api/comments",
        json={"entity_type": "spaceship", "entity_id": 1, "body": "nope"},
        headers=auth,
    )
    assert res.status_code == 400


# ---------- Module 9: approvals ----------
def test_approval_request_and_approve_offer(client, auth):
    app_id = _first_application_id(client, auth)
    res = client.post("/api/approvals", json={"application_id": app_id, "kind": "offer"}, headers=auth)
    assert res.status_code == 200
    approval = res.json()
    assert approval["status"] == "Pending"
    assert approval["candidate_name"]

    res = client.post(
        f"/api/approvals/{approval['id']}/decide",
        json={"status": "Approved", "note": "Green light"},
        headers=auth,
    )
    assert res.status_code == 200
    decided = res.json()
    assert decided["status"] == "Approved" and decided["decided_by"]
    # offer approval moves the application to Offer stage
    apps = client.get("/api/applications", headers=auth).json()
    assert next(a for a in apps if a["id"] == app_id)["stage"] == "Offer"


def test_approval_validation(client, auth):
    app_id = _first_application_id(client, auth)
    assert client.post("/api/approvals", json={"application_id": 99999}, headers=auth).status_code == 404
    assert client.post("/api/approvals", json={"application_id": app_id, "kind": "party"},
                       headers=auth).status_code == 400
    res = client.post("/api/approvals", json={"application_id": app_id}, headers=auth)
    assert client.post(f"/api/approvals/{res.json()['id']}/decide", json={"status": "Maybe"},
                       headers=auth).status_code == 400


def test_approvals_filter_by_status(client, auth):
    res = client.get("/api/approvals?status=Pending", headers=auth)
    assert res.status_code == 200
    assert all(a["status"] == "Pending" for a in res.json())


# ---------- Module 4: emails ----------
def test_email_templates_seeded(client, auth):
    res = client.get("/api/email-templates", headers=auth)
    assert res.status_code == 200
    templates = res.json()
    assert templates
    assert all("kind" in t and "subject" in t and "body" in t for t in templates)


def test_email_compose_edit_send_history(client, auth):
    kind = client.get("/api/email-templates", headers=auth).json()[0]["kind"]
    res = client.post("/api/emails/compose", json={"candidate_id": 1, "template_kind": kind}, headers=auth)
    assert res.status_code == 200
    draft = res.json()
    assert draft["status"] == "Draft"
    assert "{candidate}" not in draft["body"]  # placeholders rendered

    res = client.patch(f"/api/emails/{draft['id']}", json={"subject": "Edited subject"}, headers=auth)
    assert res.status_code == 200 and res.json()["subject"] == "Edited subject"

    res = client.post(f"/api/emails/{draft['id']}/send", headers=auth)
    assert res.status_code == 200
    sent = res.json()
    assert sent["status"] == "Sent" and sent["sent_at"]

    # sent emails are immutable
    assert client.patch(f"/api/emails/{draft['id']}", json={"subject": "x"}, headers=auth).status_code == 400
    assert client.post(f"/api/emails/{draft['id']}/send", headers=auth).status_code == 400

    history = client.get("/api/emails?candidate_id=1&status=Sent", headers=auth).json()
    assert any(m["id"] == draft["id"] for m in history)


def test_email_compose_unknown_template(client, auth):
    res = client.post("/api/emails/compose", json={"candidate_id": 1, "template_kind": "nonexistent"},
                      headers=auth)
    assert res.status_code == 404


# ---------- Module 5: talent pools ----------
def test_pool_lifecycle(client, auth):
    res = client.post(
        "/api/pools",
        json={"name": "Test Python Pool", "description": "temp", "skills": ["Python", "SQL"]},
        headers=auth,
    )
    assert res.status_code == 200
    pool = res.json()
    assert pool["member_count"] == 0

    res = client.post(f"/api/pools/{pool['id']}/members", json={"candidate_id": 1}, headers=auth)
    assert res.status_code == 200 and res.json()["already_member"] is False
    res = client.post(f"/api/pools/{pool['id']}/members", json={"candidate_id": 1}, headers=auth)
    assert res.json()["already_member"] is True

    members = client.get(f"/api/pools/{pool['id']}/members", headers=auth).json()
    assert len(members) == 1 and members[0]["id"] == 1

    res = client.get(f"/api/pools/{pool['id']}/recommendations", headers=auth)
    assert res.status_code == 200
    assert all(r["id"] != 1 for r in res.json())  # members excluded

    res = client.get(f"/api/pools/{pool['id']}/export", headers=auth)
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("text/csv")
    assert "Name,Title,Location" in res.text

    res = client.delete(f"/api/pools/{pool['id']}/members/1", headers=auth)
    assert res.status_code == 200
    assert client.get(f"/api/pools/{pool['id']}/members", headers=auth).json() == []

    assert client.delete(f"/api/pools/{pool['id']}", headers=auth).json()["ok"]
    assert client.get(f"/api/pools/{pool['id']}/members", headers=auth).status_code == 404


def test_pools_seeded(client, auth):
    assert client.get("/api/pools", headers=auth).json()


# ---------- Module 10: documents ----------
def test_documents_list_get_download(client, auth):
    docs = client.get("/api/documents", headers=auth).json()
    assert docs
    doc = client.get(f"/api/documents/{docs[0]['id']}", headers=auth).json()
    assert "content" in doc and doc["versions"]

    res = client.get(f"/api/documents/{docs[0]['id']}/download", headers=auth)
    assert res.status_code == 200
    assert "attachment" in res.headers["content-disposition"]

    # kind + name filters
    kind = docs[0]["kind"]
    filtered = client.get(f"/api/documents?kind={kind}", headers=auth).json()
    assert all(d["kind"] == kind for d in filtered)
    assert client.get("/api/documents/99999", headers=auth).status_code == 404


# ---------- Admin panel ----------
def test_admin_users_crud_and_guards(client, auth):
    users = client.get("/api/admin/users", headers=auth).json()
    assert any(u["email"] == "demo@talentos.ai" and u["is_admin"] for u in users)

    res = client.post(
        "/api/admin/users",
        json={"email": "new@talentos.ai", "full_name": "New Person", "password": "longenough1"},
        headers=auth,
    )
    assert res.status_code == 200
    new_user = res.json()

    # duplicate email + short password rejected
    assert client.post("/api/admin/users",
                       json={"email": "new@talentos.ai", "full_name": "Dup", "password": "longenough1"},
                       headers=auth).status_code == 400
    assert client.post("/api/admin/users",
                       json={"email": "short@talentos.ai", "full_name": "S", "password": "short"},
                       headers=auth).status_code == 400

    res = client.patch(f"/api/admin/users/{new_user['id']}", json={"role": "Sourcer", "active": False},
                       headers=auth)
    assert res.status_code == 200
    assert res.json()["role"] == "Sourcer" and res.json()["active"] is False

    # self-demotion / self-deactivation guards
    me = next(u for u in users if u["email"] == "demo@talentos.ai")
    assert client.patch(f"/api/admin/users/{me['id']}", json={"is_admin": False},
                        headers=auth).status_code == 400
    assert client.patch(f"/api/admin/users/{me['id']}", json={"active": False},
                        headers=auth).status_code == 400


def test_admin_audit_and_usage(client, auth):
    logs = client.get("/api/admin/audit-logs", headers=auth).json()
    assert logs and all("action" in entry for entry in logs)

    usage = client.get("/api/admin/usage", headers=auth).json()
    for key in ("users", "candidates", "jobs", "applications", "interviews",
                "emails_sent", "documents", "ai_operations", "storage_bytes"):
        assert key in usage


def test_admin_requires_admin(client, auth):
    # recruiter@talentos.ai is seeded as non-admin
    res = client.post("/api/auth/login-json",
                      json={"email": "recruiter@talentos.ai", "password": "demo1234"})
    assert res.status_code == 200
    non_admin = {"Authorization": f"Bearer {res.json()['access_token']}"}
    assert client.get("/api/admin/users", headers=non_admin).status_code == 403


# ---------- Module 6: executive analytics ----------
def test_executive_analytics_shape_and_filters(client, auth):
    body = client.get("/api/analytics/executive", headers=auth).json()
    for key in ("kpis", "funnel", "sources", "departments", "locations",
                "languages", "top_skills", "filters"):
        assert key in body
    assert len(body["funnel"]) == 6
    assert body["kpis"]["total_applications"] > 0

    dept = body["filters"]["departments"][0]
    filtered = client.get(f"/api/analytics/executive?department={dept}", headers=auth).json()
    assert filtered["kpis"]["total_applications"] <= body["kpis"]["total_applications"]


# ---------- Module 8: match breakdown ----------
def test_match_breakdown(client, auth):
    app_id = _first_application_id(client, auth)
    res = client.get(f"/api/applications/{app_id}/match-breakdown", headers=auth)
    assert res.status_code == 200
    assert client.get("/api/applications/99999/match-breakdown", headers=auth).status_code == 404


# ---------- Module 3: interview AI summary ----------
def test_interview_ai_summary(client, auth):
    interviews = client.get("/api/interviews", headers=auth).json()
    assert interviews
    res = client.post(f"/api/interviews/{interviews[0]['id']}/ai-summary", headers=auth)
    assert res.status_code == 200
    assert res.json()["summary"]
    assert client.post("/api/interviews/99999/ai-summary", headers=auth).status_code == 404


# ---------- Global search ----------
def test_global_search(client, auth):
    candidates = client.get("/api/candidates", headers=auth).json()
    first_name = candidates[0]["name"].split()[0]
    res = client.get(f"/api/search?q={first_name}", headers=auth)
    assert res.status_code == 200
    hits = res.json()
    assert hits and len(hits) <= 20
    assert all({"type", "id", "title", "link"} <= set(h) for h in hits)
    assert client.get("/api/search?q=", headers=auth).status_code == 422


# ---------- Copilot context ----------
def test_copilot_context_shape(client, auth):
    body = client.get("/api/copilot/context", headers=auth).json()
    for key in ("interviews", "pending_approvals", "email_drafts", "new_candidates_48h"):
        assert key in body


# ---------- auth guard ----------
def test_v2_requires_auth(client):
    assert client.get("/api/pools").status_code == 401
    assert client.get("/api/documents").status_code == 401
    assert client.get("/api/search?q=test").status_code == 401
