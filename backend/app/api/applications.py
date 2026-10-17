from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import loads
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import Activity, Application, Candidate, Job
from app.models.schemas import ApplicationCreate, ApplicationOut, StageUpdate
from app.platform.permissions import require_permission
from app.services import ai_service

router = APIRouter(
    prefix="/api/applications", tags=["applications"], dependencies=[Depends(get_current_user)]
)

STAGES = ["Applied", "Screening", "Interview", "Final", "Offer", "Rejected"]


def _to_out(a: Application, db: Session) -> ApplicationOut:
    cand = db.query(Candidate).get(a.candidate_id)
    job = db.query(Job).get(a.job_id)
    return ApplicationOut(
        id=a.id, job_id=a.job_id, candidate_id=a.candidate_id, stage=a.stage,
        match_score=a.match_score, skills_match=a.skills_match,
        experience_match=a.experience_match, education_match=a.education_match,
        match_explanation=a.match_explanation, created_at=a.created_at,
        candidate_name=cand.name if cand else "Unknown",
        candidate_title=cand.current_title if cand else "",
        job_title=job.title if job else "Unknown",
    )


@router.get("", response_model=list[ApplicationOut], dependencies=[Depends(require_permission("candidates.read"))])
def list_applications(
    job_id: int | None = Query(None),
    candidate_id: int | None = Query(None),
    stage: str = Query(""),
    db: Session = Depends(get_db),
):
    q = db.query(Application)
    if job_id:
        q = q.filter(Application.job_id == job_id)
    if candidate_id:
        q = q.filter(Application.candidate_id == candidate_id)
    if stage:
        q = q.filter(Application.stage == stage)
    return [_to_out(a, db) for a in q.order_by(Application.match_score.desc()).all()]


@router.post("", response_model=ApplicationOut, dependencies=[Depends(require_permission("candidates.write"))])
def create_application(payload: ApplicationCreate, db: Session = Depends(get_db)):
    job = db.query(Job).get(payload.job_id)
    cand = db.query(Candidate).get(payload.candidate_id)
    if not job or not cand:
        raise HTTPException(404, "Job or candidate not found")
    existing = (
        db.query(Application)
        .filter(Application.job_id == job.id, Application.candidate_id == cand.id)
        .first()
    )
    if existing:
        raise HTTPException(409, f"{cand.name} is already in the pipeline for {job.title}")

    match = ai_service.compute_match(
        {"skills": loads(cand.skills), "years_experience": cand.years_experience,
         "education": loads(cand.education)},
        {"required_skills": loads(job.required_skills),
         "preferred_skills": loads(job.preferred_skills), "seniority": job.seniority},
    )
    a = Application(job_id=job.id, candidate_id=cand.id, stage=payload.stage, **match)
    db.add(a)
    db.add(Activity(kind="pipeline", message=f"{cand.name} added to {job.title} pipeline"))
    db.commit()
    db.refresh(a)
    return _to_out(a, db)


@router.patch("/{app_id}/stage", response_model=ApplicationOut, dependencies=[Depends(require_permission("candidates.write"))])
def update_stage(app_id: int, payload: StageUpdate, db: Session = Depends(get_db)):
    if payload.stage not in STAGES:
        raise HTTPException(400, f"Invalid stage. Must be one of {STAGES}")
    a = db.query(Application).get(app_id)
    if not a:
        raise HTTPException(404, "Application not found")
    old = a.stage
    a.stage = payload.stage
    cand = db.query(Candidate).get(a.candidate_id)
    db.add(Activity(
        kind="pipeline",
        message=f"{cand.name if cand else 'Candidate'} moved {old} → {payload.stage}",
    ))
    db.commit()
    db.refresh(a)
    return _to_out(a, db)


@router.delete("/{app_id}", dependencies=[Depends(require_permission("candidates.write"))])
def delete_application(app_id: int, db: Session = Depends(get_db)):
    a = db.query(Application).get(app_id)
    if not a:
        raise HTTPException(404, "Application not found")
    db.delete(a)
    db.commit()
    return {"ok": True}
