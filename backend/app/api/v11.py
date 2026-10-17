"""V1.1 endpoints: comparison, insights, timeline, notifications, NL search,
bulk actions, PDF reports, and dashboard extras.

All routes are additive — no existing v1.0 endpoint is modified.
"""

from datetime import datetime, timedelta, timezone
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.api.deps import loads
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import (
    Activity,
    Application,
    Candidate,
    Interview,
    Job,
    Notification,
)
from app.models.schemas import (
    BulkActionRequest,
    CompareRequest,
    NLSearchRequest,
    NotificationOut,
    TimelineEvent,
)
from app.platform.permissions import has_permission, require_permission
from app.services import insights_service, report_service
from app.services.ai_service import SKILL_BANK

router = APIRouter(prefix="/api", tags=["v1.1"], dependencies=[Depends(get_current_user)])


def _candidate_dict(c: Candidate) -> dict:
    return {
        "id": c.id,
        "name": c.name,
        "email": c.email,
        "phone": c.phone,
        "current_title": c.current_title,
        "current_employer": c.current_employer,
        "years_experience": c.years_experience,
        "skills": loads(c.skills),
        "experience": loads(c.experience),
        "education": loads(c.education),
        "projects": loads(c.projects),
        "certificates": loads(c.certificates),
        "languages": loads(c.languages),
        "strengths": loads(c.strengths),
        "weaknesses": loads(c.weaknesses),
        "tags": loads(c.tags),
    }


def _job_dict(j: Job) -> dict:
    return {
        "id": j.id,
        "title": j.title,
        "seniority": j.seniority,
        "required_skills": loads(j.required_skills),
        "preferred_skills": loads(j.preferred_skills),
    }


# ---------------- Feature 1: AI Candidate Comparison ----------------
@router.post("/candidates/compare", dependencies=[Depends(require_permission("candidates.read"))])
def compare_candidates(payload: CompareRequest, db: Session = Depends(get_db)):
    if not 2 <= len(payload.candidate_ids) <= 5:
        raise HTTPException(400, "Select between 2 and 5 candidates to compare")
    candidates = [db.query(Candidate).get(cid) for cid in payload.candidate_ids]
    missing = [cid for cid, c in zip(payload.candidate_ids, candidates) if c is None]
    if missing:
        raise HTTPException(404, f"Candidates not found: {missing}")
    job = db.query(Job).get(payload.job_id) if payload.job_id else None
    result = insights_service.compare_candidates(
        [_candidate_dict(c) for c in candidates], _job_dict(job) if job else None
    )
    db.add(Activity(kind="ai", message=f"AI compared {len(candidates)} candidates"))
    db.commit()
    return result


# ---------------- Feature 2: AI Resume Insights ----------------
@router.get("/candidates/{candidate_id}/insights", dependencies=[Depends(require_permission("candidates.read"))])
def candidate_insights(candidate_id: int, db: Session = Depends(get_db)):
    c = db.query(Candidate).get(candidate_id)
    if not c:
        raise HTTPException(404, "Candidate not found")
    return insights_service.candidate_insights(_candidate_dict(c), c.resume_text or "")


# ---------------- Feature 4: Candidate Timeline ----------------
@router.get("/candidates/{candidate_id}/timeline", response_model=list[TimelineEvent], dependencies=[Depends(require_permission("candidates.read"))])
def candidate_timeline(candidate_id: int, db: Session = Depends(get_db)):
    c = db.query(Candidate).get(candidate_id)
    if not c:
        raise HTTPException(404, "Candidate not found")

    events: list[TimelineEvent] = [
        TimelineEvent(kind="submitted", title="Application Submitted",
                      detail=f"Source: {c.source or 'Upload'}", timestamp=c.created_at),
        TimelineEvent(kind="parsed", title="Resume Parsed",
                      detail=f"{c.resume_filename or 'resume'} processed by AI", timestamp=c.created_at),
    ]
    apps = db.query(Application).filter(Application.candidate_id == c.id).all()
    stage_rank = {"Applied": 0, "Screening": 1, "Interview": 2, "Final": 3, "Offer": 4, "Rejected": 5}
    for a in apps:
        job = db.query(Job).get(a.job_id)
        jt = job.title if job else "a job"
        events.append(TimelineEvent(kind="applied", title=f"Added to {jt}",
                                    detail=f"AI match {a.match_score:.0f}%", timestamp=a.created_at))
        rank = stage_rank.get(a.stage, 0)
        if rank >= 1 and a.stage != "Rejected":
            events.append(TimelineEvent(kind="screening", title="Screening",
                                        detail=jt, timestamp=a.updated_at))
        for iv in db.query(Interview).filter(Interview.application_id == a.id).all():
            events.append(TimelineEvent(kind="interview", title=f"Interview: {iv.title}",
                                        detail=f"{iv.kind} · {iv.interviewer or 'TBD'}",
                                        timestamp=iv.scheduled_at or iv.created_at))
        if a.stage == "Offer":
            events.append(TimelineEvent(kind="offer", title="Offer",
                                        detail=jt, timestamp=a.updated_at))
        if a.stage == "Rejected":
            events.append(TimelineEvent(kind="rejected", title="Rejected",
                                        detail=jt, timestamp=a.updated_at))

    events.sort(key=lambda e: (e.timestamp or datetime.min))
    return events


# ---------------- Feature 5: Smart Notifications ----------------
def _sync_notifications(db: Session) -> None:
    """Derive fresh notifications from live data; dedupe on title."""
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    two_weeks = now - timedelta(days=14)
    soon = now + timedelta(days=2)

    new_candidates = [
        (c.id, c.name, c.created_at)
        for c in db.query(Candidate).order_by(Candidate.created_at.desc()).limit(3).all()
        if c.created_at and c.created_at >= now - timedelta(days=3)
    ]
    interviews_soon = []
    for iv in db.query(Interview).filter(Interview.status == "Scheduled").all():
        if iv.scheduled_at and now <= iv.scheduled_at <= soon:
            app_ = db.query(Application).get(iv.application_id)
            cand = db.query(Candidate).get(app_.candidate_id) if app_ else None
            interviews_soon.append((iv.id, iv.title, cand.name if cand else "Candidate", iv.scheduled_at))
    offers = []
    for a in db.query(Application).filter(Application.stage == "Offer").all():
        cand = db.query(Candidate).get(a.candidate_id)
        job = db.query(Job).get(a.job_id)
        if cand and job:
            offers.append((cand.name, job.title))
    stale = []
    for a in db.query(Application).filter(Application.stage.in_(["Applied", "Screening"])).all():
        anchor = a.updated_at or a.created_at
        if anchor and anchor < two_weeks:
            cand = db.query(Candidate).get(a.candidate_id)
            if cand:
                stale.append((cand.id, cand.name, (now - anchor).days))
    feedback = []
    for iv in db.query(Interview).filter(Interview.status == "Completed").all():
        app_ = db.query(Application).get(iv.application_id)
        cand = db.query(Candidate).get(app_.candidate_id) if app_ else None
        if cand and iv.notes:
            feedback.append((cand.name, iv.interviewer or "The interviewer"))

    derived = insights_service.build_notifications({
        "new_candidates": new_candidates,
        "interviews_soon": interviews_soon,
        "offers": offers,
        "stale": stale,
        "feedback": feedback,
    })
    existing_titles = {n.title for n in db.query(Notification).all()}
    for d in derived:
        if d["title"] not in existing_titles:
            db.add(Notification(**d))
    db.commit()


@router.get("/notifications", response_model=list[NotificationOut], dependencies=[Depends(require_permission("notifications.read"))])
def list_notifications(db: Session = Depends(get_db)):
    _sync_notifications(db)
    return (
        db.query(Notification)
        .order_by(Notification.read.asc(), Notification.created_at.desc())
        .limit(30)
        .all()
    )


@router.post("/notifications/{notification_id}/read", response_model=NotificationOut, dependencies=[Depends(require_permission("notifications.read"))])
def mark_read(notification_id: int, db: Session = Depends(get_db)):
    n = db.query(Notification).get(notification_id)
    if not n:
        raise HTTPException(404, "Notification not found")
    n.read = True
    db.commit()
    db.refresh(n)
    return n


@router.post("/notifications/read-all", dependencies=[Depends(require_permission("notifications.read"))])
def mark_all_read(db: Session = Depends(get_db)):
    db.query(Notification).filter(Notification.read.is_(False)).update({"read": True})
    db.commit()
    return {"ok": True}


# ---------------- Feature 8: Bulk Actions ----------------
@router.post("/candidates/bulk", dependencies=[Depends(require_permission("candidates.bulk"))])
def bulk_action(payload: BulkActionRequest, db: Session = Depends(get_db),
                user=Depends(get_current_user)):
    if payload.action.lower() == "delete" and not has_permission(user, "candidates.delete"):
        raise HTTPException(403, "Requires permission: candidates.delete")
    candidates = [c for c in (db.query(Candidate).get(cid) for cid in payload.candidate_ids) if c]
    if not candidates:
        raise HTTPException(404, "No matching candidates")
    action = payload.action.lower()
    affected = 0

    if action == "delete":
        for c in candidates:
            db.add(Activity(kind="candidate", message=f"Candidate removed (bulk): {c.name}"))
            db.delete(c)
            affected += 1
    elif action in ("reject", "move"):
        stage = "Rejected" if action == "reject" else (payload.stage or "")
        if stage not in ("Applied", "Screening", "Interview", "Final", "Offer", "Rejected"):
            raise HTTPException(400, f"Invalid stage: {stage!r}")
        for c in candidates:
            apps = db.query(Application).filter(Application.candidate_id == c.id).all()
            for a in apps:
                a.stage = stage
                affected += 1
            if apps:
                db.add(Activity(kind="pipeline", message=f"{c.name} moved to {stage} (bulk)"))
    elif action == "email":
        kind = (payload.email_kind or "invitation").lower()
        drafts = []
        for c in candidates:
            if kind == "rejection":
                body = (
                    f"Dear {c.name},\n\nThank you for your application. After careful "
                    f"consideration we have decided to move forward with other candidates. "
                    f"We would be glad to keep your profile on file.\n\nBest regards,\nThe Recruiting Team"
                )
                subject = "Update on your application"
            elif kind == "offer":
                body = (
                    f"Dear {c.name},\n\nWe are delighted to extend you an offer. Attached you "
                    f"will find the full terms. We would love to have you on the team.\n\n"
                    f"Best regards,\nThe Recruiting Team"
                )
                subject = "Your offer from TalentOS"
            else:
                body = (
                    f"Dear {c.name},\n\nThank you for applying. We were impressed by your "
                    f"background and would like to invite you to a 60-minute interview. "
                    f"Please reply with two or three slots that suit you.\n\nBest regards,\nThe Recruiting Team"
                )
                subject = "Interview invitation"
            drafts.append({"candidate_id": c.id, "name": c.name, "email": c.email,
                           "subject": subject, "body": body})
            affected += 1
        db.add(Activity(kind="candidate", message=f"Generated {len(drafts)} {kind} email draft(s)"))
        db.commit()
        return {"ok": True, "affected": affected, "drafts": drafts}
    else:
        raise HTTPException(400, f"Unknown action: {payload.action!r}")

    db.commit()
    return {"ok": True, "affected": affected}


# ---------------- Feature 9: Advanced (natural language) Search ----------------
@router.post("/candidates/search", dependencies=[Depends(require_permission("candidates.read"))])
def nl_search(payload: NLSearchRequest, db: Session = Depends(get_db)):
    filters = insights_service.parse_search_query(payload.query, SKILL_BANK)
    # v2.0: stage filter ("rejected candidates with ...") joins through applications
    stage_ids: set[int] | None = None
    if filters.get("stage"):
        stage_ids = {
            a.candidate_id
            for a in db.query(Application).filter(Application.stage == filters["stage"]).all()
        }
    busy_ids: set[int] = set()
    if filters.get("available"):
        busy_ids = {
            a.candidate_id
            for a in db.query(Application)
            .filter(Application.stage.in_(["Interview", "Final", "Offer"]))
            .all()
        }
    results = []
    for c in db.query(Candidate).all():
        skills = {s.lower() for s in loads(c.skills)}
        if filters["skills"] and not all(
            any(f.lower() in s or s in f.lower() for s in skills) for f in filters["skills"]
        ):
            continue
        if filters["location"] and filters["location"].lower() not in (c.location or "").lower():
            continue
        if filters["min_years"] and c.years_experience < filters["min_years"]:
            continue
        if filters["max_years"] and c.years_experience > filters["max_years"]:
            continue
        if stage_ids is not None and c.id not in stage_ids:
            continue
        if filters.get("available") and c.id in busy_ids:
            continue
        results.append({
            "id": c.id,
            "name": c.name,
            "current_title": c.current_title,
            "location": c.location,
            "years_experience": c.years_experience,
            "skills": loads(c.skills),
            "tags": loads(c.tags),
        })
    return {"filters": filters, "results": results, "count": len(results)}


# ---------------- Feature 10: PDF Reports ----------------
def _pdf_response(data: bytes, filename: str) -> Response:
    # Headers are latin-1 on the wire: send an ASCII-safe filename plus the real
    # one RFC 5987-encoded, so names like "Zoë Łukasz" neither 500 nor get mangled.
    ascii_name = "".join(
        ch for ch in filename.encode("ascii", "ignore").decode() if ch.isalnum() or ch in "._-"
    ) or "report.pdf"
    return Response(
        content=data,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f'attachment; filename="{ascii_name}"; filename*=UTF-8\'\'{quote(filename)}'
            )
        },
    )


def _app_rows(db: Session, apps: list[Application]) -> list[dict]:
    rows = []
    for a in apps:
        cand = db.query(Candidate).get(a.candidate_id)
        job = db.query(Job).get(a.job_id)
        rows.append({
            "candidate_name": cand.name if cand else "Unknown",
            "job_title": job.title if job else "Unknown",
            "stage": a.stage,
            "match_score": a.match_score,
        })
    return rows


@router.get("/reports/candidate/{candidate_id}", dependencies=[Depends(require_permission("reports.export"))])
def report_candidate(candidate_id: int, db: Session = Depends(get_db)):
    c = db.query(Candidate).get(candidate_id)
    if not c:
        raise HTTPException(404, "Candidate not found")
    apps = db.query(Application).filter(Application.candidate_id == c.id).all()
    data = _candidate_dict(c)
    data["ai_summary"] = c.ai_summary
    data["location"] = c.location
    pdf = report_service.candidate_report(data, _app_rows(db, apps))
    return _pdf_response(pdf, f"candidate_{c.name.replace(' ', '_').lower()}.pdf")


@router.get("/reports/job/{job_id}", dependencies=[Depends(require_permission("reports.export"))])
def report_job(job_id: int, db: Session = Depends(get_db)):
    j = db.query(Job).get(job_id)
    if not j:
        raise HTTPException(404, "Job not found")
    apps = db.query(Application).filter(Application.job_id == j.id).all()
    job = {
        "title": j.title, "department": j.department, "location": j.location,
        "work_mode": j.work_mode, "seniority": j.seniority, "status": j.status,
        "salary_min": j.salary_min, "salary_max": j.salary_max, "currency": j.currency,
        "summary": j.summary, "required_skills": loads(j.required_skills),
    }
    pdf = report_service.job_report(job, _app_rows(db, apps))
    return _pdf_response(pdf, f"job_{j.title.replace(' ', '_').lower()}.pdf")


@router.get("/reports/pipeline", dependencies=[Depends(require_permission("reports.export"))])
def report_pipeline(db: Session = Depends(get_db)):
    stages: dict[str, list[dict]] = {}
    for s in ["Applied", "Screening", "Interview", "Final", "Offer", "Rejected"]:
        apps = db.query(Application).filter(Application.stage == s).all()
        stages[s] = _app_rows(db, apps)
    return _pdf_response(report_service.pipeline_report(stages), "hiring_pipeline.pdf")


@router.get("/reports/interviews", dependencies=[Depends(require_permission("reports.export"))])
def report_interviews(db: Session = Depends(get_db)):
    rows = []
    for iv in db.query(Interview).order_by(Interview.scheduled_at.asc()).all():
        app_ = db.query(Application).get(iv.application_id)
        cand = db.query(Candidate).get(app_.candidate_id) if app_ else None
        job = db.query(Job).get(app_.job_id) if app_ else None
        rows.append({
            "title": iv.title,
            "candidate_name": cand.name if cand else "Unknown",
            "job_title": job.title if job else "Unknown",
            "interviewer": iv.interviewer,
            "scheduled_at": iv.scheduled_at.strftime("%d %b %Y, %H:%M") if iv.scheduled_at else None,
            "status": iv.status, "decision": iv.decision,
            "score": iv.score, "notes": iv.notes,
        })
    return _pdf_response(report_service.interview_report(rows), "interview_report.pdf")


@router.get("/reports/analytics", dependencies=[Depends(require_permission("reports.export"))])
def report_analytics(db: Session = Depends(get_db)):
    from app.api.dashboard import analytics

    return _pdf_response(report_service.analytics_report(analytics(db)), "analytics_report.pdf")


# ---------------- Feature 6: Dashboard extras ----------------
@router.get("/dashboard/extras", dependencies=[Depends(require_permission("analytics.read"))])
def dashboard_extras(db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    week_ago = now - timedelta(days=7)
    prev_week = now - timedelta(days=14)
    apps = db.query(Application).all()

    def _count(pred) -> int:
        return sum(1 for a in apps if pred(a))

    this_week = _count(lambda a: a.created_at and a.created_at >= week_ago)
    last_week = _count(lambda a: a.created_at and prev_week <= a.created_at < week_ago)
    interviews_week = sum(
        1 for iv in db.query(Interview).all()
        if iv.created_at and iv.created_at >= week_ago
    )
    offers_week = _count(lambda a: a.stage == "Offer" and a.updated_at and a.updated_at >= week_ago)

    # Time to hire: age of applications that reached Offer
    offer_ages = [
        (a.updated_at - a.created_at).days
        for a in apps
        if a.stage == "Offer" and a.created_at and a.updated_at
    ]
    avg_time_to_hire = round(sum(offer_ages) / len(offer_ages), 1) if offer_ages else 0.0

    # AI recommendation: best actionable next step
    recommendation = None
    ranked = sorted(
        (a for a in apps if a.stage in ("Applied", "Screening")),
        key=lambda a: a.match_score, reverse=True,
    )
    if ranked:
        cand = db.query(Candidate).get(ranked[0].candidate_id)
        job = db.query(Job).get(ranked[0].job_id)
        if cand and job:
            recommendation = {
                "candidate_id": cand.id,
                "candidate_name": cand.name,
                "job_title": job.title,
                "match_score": ranked[0].match_score,
                "action": "Move to Interview" if ranked[0].stage == "Screening" else "Start screening",
                "reason": (
                    f"{cand.name} is your highest-scoring waiting candidate "
                    f"({ranked[0].match_score:.0f}% for {job.title}) and has not moved stage yet."
                ),
            }

    recent_candidates = [
        {"id": c.id, "name": c.name, "title": c.current_title, "created_at": c.created_at.isoformat() if c.created_at else None}
        for c in db.query(Candidate).order_by(Candidate.created_at.desc()).limit(5).all()
    ]
    recent_jobs = [
        {"id": j.id, "title": j.title, "status": j.status, "created_at": j.created_at.isoformat() if j.created_at else None}
        for j in db.query(Job).order_by(Job.created_at.desc()).limit(5).all()
    ]

    return {
        "weekly": {
            "applications_this_week": this_week,
            "applications_last_week": last_week,
            "interviews_scheduled_week": interviews_week,
            "offers_week": offers_week,
        },
        "avg_time_to_hire_days": avg_time_to_hire,
        "recommendation": recommendation,
        "recent_candidates": recent_candidates,
        "recent_jobs": recent_jobs,
    }
