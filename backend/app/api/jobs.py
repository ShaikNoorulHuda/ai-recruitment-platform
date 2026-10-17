from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from sqlalchemy.orm import Session

from app.api.deps import dumps, loads
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import Activity, Application, Job, User
from app.models.schemas import JDGenerateRequest, JobCreate, JobOut, JobUpdate
from app.platform.permissions import require_permission
from app.services import ai_service, parser_service

router = APIRouter(prefix="/api/jobs", tags=["jobs"], dependencies=[Depends(get_current_user)])

LIST_FIELDS = [
    "responsibilities", "required_skills", "preferred_skills",
    "soft_skills", "keywords", "interview_questions",
]


def _to_out(job: Job, db: Session) -> JobOut:
    data = {c.name: getattr(job, c.name) for c in Job.__table__.columns}
    for f in LIST_FIELDS:
        data[f] = loads(data[f])
    data["applicant_count"] = (
        db.query(Application).filter(Application.job_id == job.id).count()
    )
    return JobOut(**data)


@router.get("", response_model=list[JobOut], dependencies=[Depends(require_permission("jobs.read"))])
def list_jobs(
    q: str = Query("", description="search"),
    status: str = Query(""),
    department: str = Query(""),
    db: Session = Depends(get_db),
):
    query = db.query(Job)
    if q:
        query = query.filter(Job.title.ilike(f"%{q}%"))
    if status:
        query = query.filter(Job.status == status)
    if department:
        query = query.filter(Job.department == department)
    jobs = query.order_by(Job.created_at.desc()).all()
    return [_to_out(j, db) for j in jobs]


@router.post("", response_model=JobOut, dependencies=[Depends(require_permission("jobs.write"))])
def create_job(payload: JobCreate, db: Session = Depends(get_db)):
    data = payload.model_dump()
    for f in LIST_FIELDS:
        data[f] = dumps(data[f])
    job = Job(**data)
    db.add(job)
    db.add(Activity(kind="job", message=f"Job created: {job.title}"))
    db.commit()
    db.refresh(job)
    return _to_out(job, db)


@router.get("/{job_id}", response_model=JobOut, dependencies=[Depends(require_permission("jobs.read"))])
def get_job(job_id: int, db: Session = Depends(get_db)):
    job = db.query(Job).get(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return _to_out(job, db)


@router.patch("/{job_id}", response_model=JobOut, dependencies=[Depends(require_permission("jobs.write"))])
def update_job(job_id: int, payload: JobUpdate, db: Session = Depends(get_db)):
    job = db.query(Job).get(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        if field in LIST_FIELDS:
            value = dumps(value)
        setattr(job, field, value)
    db.add(Activity(kind="job", message=f"Job updated: {job.title}"))
    db.commit()
    db.refresh(job)
    return _to_out(job, db)


@router.delete("/{job_id}", dependencies=[Depends(require_permission("jobs.delete"))])
def delete_job(job_id: int, db: Session = Depends(get_db)):
    job = db.query(Job).get(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    title = job.title
    db.delete(job)
    db.add(Activity(kind="job", message=f"Job deleted: {title}"))
    db.commit()
    return {"ok": True}


@router.post("/generate", response_model=dict, dependencies=[Depends(require_permission("jobs.write"))])
def generate_jd(payload: JDGenerateRequest):
    if not payload.prompt.strip():
        raise HTTPException(400, "Prompt is empty")
    return ai_service.generate_job_description(payload.prompt)


@router.post("/generate-from-file", response_model=dict, dependencies=[Depends(require_permission("jobs.write"))])
async def generate_jd_from_file(file: UploadFile = File(...)):
    data = await file.read()
    try:
        text = parser_service.extract_text(file.filename or "upload.pdf", data)
    except ValueError as e:
        raise HTTPException(400, str(e))
    if not text.strip():
        raise HTTPException(400, "Could not extract text from the file")
    return ai_service.generate_job_description(text[:8000])
