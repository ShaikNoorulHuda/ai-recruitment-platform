from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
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
    TodoTask,
)
from app.models.schemas import ActivityOut, TaskCreate, TaskOut
from app.platform.permissions import require_permission

router = APIRouter(prefix="/api", tags=["dashboard"], dependencies=[Depends(get_current_user)])

STAGES = ["Applied", "Screening", "Interview", "Final", "Offer", "Rejected"]


@router.get("/dashboard", dependencies=[Depends(require_permission("analytics.read"))])
def dashboard(db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    week_ago = now - timedelta(days=7)

    apps = db.query(Application).all()
    stages = {s: 0 for s in STAGES}
    for a in apps:
        stages[a.stage] = stages.get(a.stage, 0) + 1

    scores = [a.match_score for a in apps if a.match_score]
    avg_match = round(sum(scores) / len(scores), 1) if scores else 0

    new_apps_week = db.query(Application).filter(Application.created_at >= week_ago).count()
    upcoming = (
        db.query(Interview)
        .filter(Interview.status == "Scheduled")
        .order_by(Interview.scheduled_at.asc())
        .limit(5)
        .all()
    )
    upcoming_out = []
    for i in upcoming:
        app_ = db.query(Application).get(i.application_id)
        cand = db.query(Candidate).get(app_.candidate_id) if app_ else None
        job = db.query(Job).get(app_.job_id) if app_ else None
        upcoming_out.append({
            "id": i.id, "title": i.title, "kind": i.kind,
            "scheduled_at": i.scheduled_at.isoformat() if i.scheduled_at else None,
            "candidate_name": cand.name if cand else "Unknown",
            "job_title": job.title if job else "Unknown",
            "interviewer": i.interviewer,
        })

    # applications per day, last 14 days
    trend = []
    for d in range(13, -1, -1):
        day = (now - timedelta(days=d)).date()
        count = sum(1 for a in apps if a.created_at and a.created_at.date() == day)
        trend.append({"date": day.isoformat()[5:], "applications": count})

    hires = stages.get("Offer", 0)
    total_active = sum(v for k, v in stages.items() if k != "Rejected")

    insights = []
    if scores:
        best = max(apps, key=lambda a: a.match_score)
        cand = db.query(Candidate).get(best.candidate_id)
        job = db.query(Job).get(best.job_id)
        if cand and job:
            insights.append(f"Strongest match right now: {cand.name} at {best.match_score:.0f}% for {job.title}.")
    stale = [a for a in apps if a.stage == "Applied" and a.created_at and a.created_at < week_ago]
    if stale:
        insights.append(f"{len(stale)} candidates have been sitting in Applied for over a week — consider screening them.")
    open_no_apps = [
        j for j in db.query(Job).filter(Job.status == "Open").all()
        if not db.query(Application).filter(Application.job_id == j.id).count()
    ]
    if open_no_apps:
        insights.append(f"{len(open_no_apps)} open job(s) have no candidates yet: {', '.join(j.title for j in open_no_apps[:3])}.")
    if avg_match and avg_match < 60:
        insights.append(f"Average match score is {avg_match}% — sourcing quality may need attention.")
    if not insights:
        insights.append("Pipeline is healthy. Keep screening candidates to maintain momentum.")

    return {
        "cards": {
            "applications": len(apps),
            "new_applications_week": new_apps_week,
            "open_jobs": db.query(Job).filter(Job.status == "Open").count(),
            "candidates": db.query(Candidate).count(),
            "interviews_scheduled": db.query(Interview).filter(Interview.status == "Scheduled").count(),
            "avg_match_score": avg_match,
            "hires_in_progress": hires,
            "active_pipeline": total_active,
        },
        "funnel": [{"stage": s, "count": stages[s]} for s in STAGES],
        "trend": trend,
        "upcoming_interviews": upcoming_out,
        "insights": insights,
    }


@router.get("/activities", response_model=list[ActivityOut], dependencies=[Depends(require_permission("analytics.read"))])
def activities(limit: int = 15, db: Session = Depends(get_db)):
    return (
        db.query(Activity).order_by(Activity.created_at.desc()).limit(limit).all()
    )


@router.get("/tasks", response_model=list[TaskOut], dependencies=[Depends(require_permission("tasks.read"))])
def list_tasks(db: Session = Depends(get_db)):
    return db.query(TodoTask).order_by(TodoTask.done.asc(), TodoTask.created_at.desc()).all()


@router.post("/tasks", response_model=TaskOut, dependencies=[Depends(require_permission("tasks.write"))])
def create_task(payload: TaskCreate, db: Session = Depends(get_db)):
    t = TodoTask(title=payload.title, due_date=payload.due_date, priority=payload.priority)
    db.add(t)
    db.commit()
    db.refresh(t)
    return t


@router.patch("/tasks/{task_id}", response_model=TaskOut, dependencies=[Depends(require_permission("tasks.write"))])
def toggle_task(task_id: int, db: Session = Depends(get_db)):
    t = db.query(TodoTask).get(task_id)
    if t:
        t.done = not t.done
        db.commit()
        db.refresh(t)
    return t


@router.delete("/tasks/{task_id}", dependencies=[Depends(require_permission("tasks.write"))])
def delete_task(task_id: int, db: Session = Depends(get_db)):
    t = db.query(TodoTask).get(task_id)
    if t:
        db.delete(t)
        db.commit()
    return {"ok": True}


@router.get("/analytics", dependencies=[Depends(require_permission("analytics.read"))])
def analytics(db: Session = Depends(get_db)):
    apps = db.query(Application).all()
    candidates = db.query(Candidate).all()

    stages = {s: 0 for s in STAGES}
    for a in apps:
        stages[a.stage] = stages.get(a.stage, 0) + 1

    # skills frequency
    skill_counts: dict[str, int] = {}
    for c in candidates:
        for s in loads(c.skills):
            skill_counts[s] = skill_counts.get(s, 0) + 1
    top_skills = sorted(skill_counts.items(), key=lambda x: -x[1])[:12]

    # match score distribution
    buckets = {"0-40": 0, "40-60": 0, "60-75": 0, "75-90": 0, "90-100": 0}
    for a in apps:
        s = a.match_score
        if s < 40:
            buckets["0-40"] += 1
        elif s < 60:
            buckets["40-60"] += 1
        elif s < 75:
            buckets["60-75"] += 1
        elif s < 90:
            buckets["75-90"] += 1
        else:
            buckets["90-100"] += 1

    # per-job stats
    job_stats = []
    for j in db.query(Job).all():
        japps = [a for a in apps if a.job_id == j.id]
        if not japps and j.status == "Archived":
            continue
        avg = round(sum(a.match_score for a in japps) / len(japps), 1) if japps else 0
        job_stats.append({
            "id": j.id,
            "job": j.title, "applications": len(japps), "avg_match": avg,
            "in_interview": sum(1 for a in japps if a.stage in ("Interview", "Final")),
            "offers": sum(1 for a in japps if a.stage == "Offer"),
        })

    # avg days in pipeline (proxy for hiring speed)
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    ages = [(now - a.created_at).days for a in apps if a.created_at and a.stage not in ("Rejected",)]
    avg_days = round(sum(ages) / len(ages), 1) if ages else 0

    scores = [a.match_score for a in apps if a.match_score]
    return {
        "funnel": [{"stage": s, "count": stages[s]} for s in STAGES],
        "avg_match_score": round(sum(scores) / len(scores), 1) if scores else 0,
        "total_applications": len(apps),
        "avg_days_in_pipeline": avg_days,
        "candidates_by_skill": [{"skill": s, "count": n} for s, n in top_skills],
        "score_distribution": [{"bucket": k, "count": v} for k, v in buckets.items()],
        "job_stats": job_stats,
    }
