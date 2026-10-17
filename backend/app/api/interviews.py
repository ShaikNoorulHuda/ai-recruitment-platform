from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import dumps, loads
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import Activity, Application, Candidate, Interview, Job
from app.models.schemas import InterviewCreate, InterviewOut, InterviewUpdate
from app.platform.permissions import require_permission
from app.services import ai_service

router = APIRouter(
    prefix="/api/interviews", tags=["interviews"], dependencies=[Depends(get_current_user)]
)


def _to_out(i: Interview, db: Session) -> InterviewOut:
    app_ = db.query(Application).get(i.application_id)
    cand = db.query(Candidate).get(app_.candidate_id) if app_ else None
    job = db.query(Job).get(app_.job_id) if app_ else None
    return InterviewOut(
        id=i.id, application_id=i.application_id, title=i.title,
        interviewer=i.interviewer, scheduled_at=i.scheduled_at,
        duration_minutes=i.duration_minutes, kind=i.kind,
        technical_questions=loads(i.technical_questions),
        behavioural_questions=loads(i.behavioural_questions),
        scenario_questions=loads(i.scenario_questions),
        rubric=loads(i.rubric), notes=i.notes, score=i.score,
        decision=i.decision, status=i.status,
        candidate_name=cand.name if cand else "Unknown",
        job_title=job.title if job else "Unknown",
    )


@router.get("", response_model=list[InterviewOut], dependencies=[Depends(require_permission("interviews.read"))])
def list_interviews(
    status: str = Query(""),
    application_id: int | None = Query(None),
    db: Session = Depends(get_db),
):
    q = db.query(Interview)
    if status:
        q = q.filter(Interview.status == status)
    if application_id:
        q = q.filter(Interview.application_id == application_id)
    return [_to_out(i, db) for i in q.order_by(Interview.scheduled_at.asc()).all()]


@router.post("", response_model=InterviewOut, dependencies=[Depends(require_permission("interviews.write"))])
def create_interview(payload: InterviewCreate, db: Session = Depends(get_db)):
    app_ = db.query(Application).get(payload.application_id)
    if not app_:
        raise HTTPException(404, "Application not found")
    job = db.query(Job).get(app_.job_id)
    cand = db.query(Candidate).get(app_.candidate_id)

    kit = ai_service.generate_interview_kit(
        {"title": job.title if job else "", "required_skills": loads(job.required_skills) if job else []},
        {"name": cand.name if cand else ""},
        payload.kind,
    )
    i = Interview(
        application_id=payload.application_id,
        title=payload.title,
        interviewer=payload.interviewer,
        scheduled_at=payload.scheduled_at,
        duration_minutes=payload.duration_minutes,
        kind=payload.kind,
        technical_questions=dumps(kit.get("technical_questions", [])),
        behavioural_questions=dumps(kit.get("behavioural_questions", [])),
        scenario_questions=dumps(kit.get("scenario_questions", [])),
        rubric=dumps(kit.get("rubric", [])),
    )
    db.add(i)
    db.add(Activity(
        kind="interview",
        message=f"Interview scheduled: {cand.name if cand else '?'} for {job.title if job else '?'}",
    ))
    db.commit()
    db.refresh(i)
    return _to_out(i, db)


@router.patch("/{interview_id}", response_model=InterviewOut, dependencies=[Depends(require_permission("interviews.write"))])
def update_interview(interview_id: int, payload: InterviewUpdate, db: Session = Depends(get_db)):
    i = db.query(Interview).get(interview_id)
    if not i:
        raise HTTPException(404, "Interview not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(i, field, value)
    db.commit()
    db.refresh(i)
    return _to_out(i, db)


@router.post("/{interview_id}/regenerate", response_model=InterviewOut, dependencies=[Depends(require_permission("interviews.write"))])
def regenerate_kit(interview_id: int, db: Session = Depends(get_db)):
    i = db.query(Interview).get(interview_id)
    if not i:
        raise HTTPException(404, "Interview not found")
    app_ = db.query(Application).get(i.application_id)
    job = db.query(Job).get(app_.job_id) if app_ else None
    cand = db.query(Candidate).get(app_.candidate_id) if app_ else None
    kit = ai_service.generate_interview_kit(
        {"title": job.title if job else "", "required_skills": loads(job.required_skills) if job else []},
        {"name": cand.name if cand else ""},
        i.kind,
    )
    i.technical_questions = dumps(kit.get("technical_questions", []))
    i.behavioural_questions = dumps(kit.get("behavioural_questions", []))
    i.scenario_questions = dumps(kit.get("scenario_questions", []))
    i.rubric = dumps(kit.get("rubric", []))
    db.commit()
    db.refresh(i)
    return _to_out(i, db)


@router.delete("/{interview_id}", dependencies=[Depends(require_permission("interviews.write"))])
def delete_interview(interview_id: int, db: Session = Depends(get_db)):
    i = db.query(Interview).get(interview_id)
    if not i:
        raise HTTPException(404, "Interview not found")
    db.delete(i)
    db.commit()
    return {"ok": True}
