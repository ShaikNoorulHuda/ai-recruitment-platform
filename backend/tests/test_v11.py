"""V1.1 endpoint tests: comparison, insights, timeline, notifications,
tags, bulk actions, NL search, reports, dashboard extras."""


def _candidate_ids(client, auth, n=3):
    res = client.get("/api/candidates", headers=auth)
    assert res.status_code == 200
    return [c["id"] for c in res.json()[:n]]


# ---------- Feature 1: comparison ----------
def test_compare_returns_rows_and_summary(client, auth):
    ids = _candidate_ids(client, auth, 3)
    res = client.post("/api/candidates/compare", json={"candidate_ids": ids, "job_id": 1}, headers=auth)
    assert res.status_code == 200
    body = res.json()
    assert len(body["candidates"]) == 3
    assert body["ai_summary"]
    row = body["candidates"][0]
    for key in ("match_score", "missing_skills", "recommended_salary", "recommendation",
                "strengths", "weaknesses", "skills", "education", "certificates"):
        assert key in row
    # sorted by score desc
    scores = [r["match_score"] for r in body["candidates"]]
    assert scores == sorted(scores, reverse=True)


def test_compare_without_job(client, auth):
    ids = _candidate_ids(client, auth, 2)
    res = client.post("/api/candidates/compare", json={"candidate_ids": ids}, headers=auth)
    assert res.status_code == 200
    assert res.json()["job"] is None


def test_compare_rejects_bad_counts(client, auth):
    res = client.post("/api/candidates/compare", json={"candidate_ids": [1]}, headers=auth)
    assert res.status_code == 400
    res = client.post("/api/candidates/compare", json={"candidate_ids": [1, 2, 3, 4, 5, 6]}, headers=auth)
    assert res.status_code == 400


def test_compare_unknown_candidate_404(client, auth):
    res = client.post("/api/candidates/compare", json={"candidate_ids": [1, 99999]}, headers=auth)
    assert res.status_code == 404


# ---------- Feature 2: insights ----------
def test_insights_shape(client, auth):
    res = client.get("/api/candidates/1/insights", headers=auth)
    assert res.status_code == 200
    body = res.json()
    for key in ("executive_summary", "career_timeline", "promotion_pattern",
                "leadership_score", "technical_score", "communication_score",
                "learning_potential", "career_stability", "red_flags", "growth_prediction"):
        assert key in body, key
    for score_key in ("leadership_score", "technical_score", "communication_score"):
        assert 0 <= body[score_key] <= 100


def test_insights_404(client, auth):
    assert client.get("/api/candidates/99999/insights", headers=auth).status_code == 404


# ---------- Feature 4: timeline ----------
def test_timeline_events(client, auth):
    res = client.get("/api/candidates/1/timeline", headers=auth)
    assert res.status_code == 200
    events = res.json()
    assert len(events) >= 2
    kinds = [e["kind"] for e in events]
    assert "submitted" in kinds and "parsed" in kinds
    # chronological order
    stamps = [e["timestamp"] for e in events if e["timestamp"]]
    assert stamps == sorted(stamps)


# ---------- Feature 5: notifications ----------
def test_notifications_and_read_flow(client, auth):
    res = client.get("/api/notifications", headers=auth)
    assert res.status_code == 200
    items = res.json()
    assert isinstance(items, list) and items
    first = items[0]
    res = client.post(f"/api/notifications/{first['id']}/read", headers=auth)
    assert res.status_code == 200 and res.json()["read"] is True
    res = client.post("/api/notifications/read-all", headers=auth)
    assert res.status_code == 200
    res = client.get("/api/notifications", headers=auth)
    assert all(n["read"] for n in res.json())


# ---------- Feature 7: tags ----------
def test_candidate_tags_roundtrip(client, auth):
    res = client.patch("/api/candidates/1", json={"tags": ["Urgent", "Remote"]}, headers=auth)
    assert res.status_code == 200
    assert res.json()["tags"] == ["Urgent", "Remote"]
    res = client.get("/api/candidates/1", headers=auth)
    assert res.json()["tags"] == ["Urgent", "Remote"]


# ---------- Feature 8: bulk ----------
def test_bulk_move_and_reject(client, auth):
    ids = _candidate_ids(client, auth, 2)
    res = client.post("/api/candidates/bulk",
                      json={"candidate_ids": ids, "action": "move", "stage": "Screening"},
                      headers=auth)
    assert res.status_code == 200 and res.json()["ok"]

    res = client.post("/api/candidates/bulk",
                      json={"candidate_ids": [ids[0]], "action": "reject"}, headers=auth)
    assert res.status_code == 200

    apps = client.get(f"/api/applications?candidate_id={ids[0]}", headers=auth).json()
    assert all(a["stage"] == "Rejected" for a in apps)


def test_bulk_email_drafts(client, auth):
    ids = _candidate_ids(client, auth, 2)
    res = client.post("/api/candidates/bulk",
                      json={"candidate_ids": ids, "action": "email", "email_kind": "rejection"},
                      headers=auth)
    assert res.status_code == 200
    drafts = res.json()["drafts"]
    assert len(drafts) == 2
    assert all("subject" in d and "body" in d for d in drafts)


def test_bulk_invalid_action(client, auth):
    res = client.post("/api/candidates/bulk",
                      json={"candidate_ids": [1], "action": "explode"}, headers=auth)
    assert res.status_code == 400


# ---------- Feature 9: NL search ----------
def test_nl_search_parses_and_filters(client, auth):
    res = client.post("/api/candidates/search",
                      json={"query": "senior Python engineers in Berlin"}, headers=auth)
    assert res.status_code == 200
    body = res.json()
    assert "Python" in body["filters"]["skills"]
    assert body["filters"]["location"].lower() == "berlin"
    assert body["filters"]["min_years"] >= 6
    for r in body["results"]:
        assert r["years_experience"] >= 6
        assert "berlin" in r["location"].lower()


def test_nl_search_skill_combo(client, auth):
    res = client.post("/api/candidates/search",
                      json={"query": "Show candidates with SQL and Spark"}, headers=auth)
    assert res.status_code == 200
    body = res.json()
    assert set(body["filters"]["skills"]) >= {"SQL", "Spark"}


# ---------- Feature 10: reports ----------
def test_pdf_reports(client, auth):
    for path in ("/api/reports/candidate/1", "/api/reports/job/1",
                 "/api/reports/pipeline", "/api/reports/interviews",
                 "/api/reports/analytics"):
        res = client.get(path, headers=auth)
        assert res.status_code == 200, path
        assert res.headers["content-type"] == "application/pdf"
        assert res.content[:4] == b"%PDF", path


# ---------- Feature 6: dashboard extras ----------
def test_dashboard_extras_shape(client, auth):
    res = client.get("/api/dashboard/extras", headers=auth)
    assert res.status_code == 200
    body = res.json()
    assert "weekly" in body and "avg_time_to_hire_days" in body
    assert "recent_candidates" in body and "recent_jobs" in body
    for key in ("applications_this_week", "applications_last_week",
                "interviews_scheduled_week", "offers_week"):
        assert key in body["weekly"]


# ---------- auth guard ----------
def test_v11_requires_auth(client):
    assert client.get("/api/notifications").status_code == 401
    assert client.post("/api/candidates/compare", json={"candidate_ids": [1, 2]}).status_code == 401
