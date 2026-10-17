from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import dumps, loads
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import Activity, Application, Candidate, Job
from app.models.schemas import CandidateOut, CandidateUpdate
from app.platform.permissions import require_permission
from app.services import ai_service, parser_service

router = APIRouter(
    prefix="/api/candidates", tags=["candidates"], dependencies=[Depends(get_current_user)]
)

LIST_FIELDS = [
    "skills", "experience", "education", "projects",
    "certificates", "languages", "strengths", "weaknesses", "tags",
]


def to_out(c: Candidate, include_resume: bool = False) -> CandidateOut:
    data = {col.name: getattr(c, col.name) for col in Candidate.__table__.columns}
    for f in LIST_FIELDS:
        data[f] = loads(data[f])
    if not include_resume:
        data["resume_text"] = ""
    return CandidateOut(**data)


@router.get("", response_model=list[CandidateOut], dependencies=[Depends(require_permission("candidates.read"))])
def list_candidates(
    q: str = Query(""),
    skill: str = Query(""),
    limit: int = Query(0, ge=0, le=500),  # v2.0: optional pagination; 0 = all (v1 behaviour)
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    query = db.query(Candidate)
    if q:
        query = query.filter(Candidate.name.ilike(f"%{q}%"))
    if skill:
        query = query.filter(Candidate.skills.ilike(f"%{skill}%"))
    query = query.order_by(Candidate.created_at.desc())
    if limit:
        query = query.offset(offset).limit(limit)
    return [to_out(c) for c in query.all()]


@router.get("/{candidate_id}", response_model=CandidateOut, dependencies=[Depends(require_permission("candidates.read"))])
def get_candidate(candidate_id: int, db: Session = Depends(get_db)):
    c = db.query(Candidate).get(candidate_id)
    if not c:
        raise HTTPException(404, "Candidate not found")
    return to_out(c, include_resume=True)


@router.patch("/{candidate_id}", response_model=CandidateOut, dependencies=[Depends(require_permission("candidates.write"))])
def update_candidate(candidate_id: int, payload: CandidateUpdate, db: Session = Depends(get_db)):
    c = db.query(Candidate).get(candidate_id)
    if not c:
        raise HTTPException(404, "Candidate not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        if field in ("skills", "tags"):
            value = dumps(value)
        setattr(c, field, value)
    db.commit()
    db.refresh(c)
    return to_out(c, include_resume=True)


@router.delete("/{candidate_id}", dependencies=[Depends(require_permission("candidates.delete"))])
def delete_candidate(candidate_id: int, db: Session = Depends(get_db)):
    c = db.query(Candidate).get(candidate_id)
    if not c:
        raise HTTPException(404, "Candidate not found")
    name = c.name
    db.delete(c)
    db.add(Activity(kind="candidate", message=f"Candidate removed: {name}"))
    db.commit()
    return {"ok": True}


def _store_candidate(db: Session, parsed: dict, filename: str, resume_text: str, job_id: int | None):
    analysis = ai_service.analyze_candidate(parsed, resume_text)
    c = Candidate(
        name=parsed.get("name") or "Unknown Candidate",
        email=parsed.get("email", ""),
        phone=parsed.get("phone", ""),
        location=parsed.get("location", ""),
        current_title=parsed.get("current_title", ""),
        current_employer=parsed.get("current_employer", ""),
        years_experience=float(parsed.get("years_experience") or 0),
        skills=dumps(parsed.get("skills", [])),
        experience=dumps(parsed.get("experience", [])),
        education=dumps(parsed.get("education", [])),
        projects=dumps(parsed.get("projects", [])),
        certificates=dumps(parsed.get("certificates", [])),
        languages=dumps(parsed.get("languages", [])),
        github=parsed.get("github", ""),
        linkedin=parsed.get("linkedin", ""),
        portfolio=parsed.get("portfolio", ""),
        visa_status=parsed.get("visa_status", ""),
        resume_filename=filename,
        resume_text=resume_text,
        ai_summary=analysis.get("ai_summary", ""),
        strengths=dumps(analysis.get("strengths", [])),
        weaknesses=dumps(analysis.get("weaknesses", [])),
        recommended_interview=analysis.get("recommended_interview", ""),
        risk_analysis=analysis.get("risk_analysis", ""),
    )
    db.add(c)
    db.flush()
    db.add(Activity(kind="candidate", message=f"Candidate added: {c.name} ({filename})"))

    if job_id:
        job = db.query(Job).get(job_id)
        if job:
            job_dict = {
                "required_skills": loads(job.required_skills),
                "preferred_skills": loads(job.preferred_skills),
                "seniority": job.seniority,
            }
            match = ai_service.compute_match(
                {"skills": parsed.get("skills", []),
                 "years_experience": c.years_experience,
                 "education": parsed.get("education", [])},
                job_dict,
            )
            db.add(Application(job_id=job.id, candidate_id=c.id, stage="Applied", **match))
            db.add(Activity(kind="pipeline", message=f"{c.name} applied to {job.title}"))
    return c


@router.post("/upload", response_model=list[CandidateOut], dependencies=[Depends(require_permission("candidates.write"))])
async def upload_resumes(
    files: list[UploadFile] = File(...),
    job_id: int | None = Query(None),
    db: Session = Depends(get_db),
):
    created = []
    errors = []
    for f in files:
        try:
            data = await f.read()
            text = parser_service.extract_text(f.filename or "resume.pdf", data)
            if not text.strip():
                errors.append(f"{f.filename}: no text extracted")
                continue
            parsed = parser_service.parse_resume(f.filename or "", text)
            created.append(_store_candidate(db, parsed, f.filename or "", text, job_id))
        except ValueError as e:
            errors.append(f"{f.filename}: {e}")
        except Exception as e:
            errors.append(f"{f.filename}: parsing failed ({type(e).__name__})")
    if not created and errors:
        raise HTTPException(400, "; ".join(errors))
    db.commit()
    return [to_out(c) for c in created]


@router.post("/{candidate_id}/reanalyze", response_model=CandidateOut, dependencies=[Depends(require_permission("candidates.write"))])
def reanalyze(candidate_id: int, db: Session = Depends(get_db)):
    c = db.query(Candidate).get(candidate_id)
    if not c:
        raise HTTPException(404, "Candidate not found")
    profile = {
        "name": c.name, "current_title": c.current_title,
        "current_employer": c.current_employer,
        "years_experience": c.years_experience,
        "skills": loads(c.skills), "education": loads(c.education),
        "projects": loads(c.projects), "certificates": loads(c.certificates),
        "github": c.github, "portfolio": c.portfolio,
    }
    analysis = ai_service.analyze_candidate(profile, c.resume_text or "")
    c.ai_summary = analysis.get("ai_summary", "")
    c.strengths = dumps(analysis.get("strengths", []))
    c.weaknesses = dumps(analysis.get("weaknesses", []))
    c.recommended_interview = analysis.get("recommended_interview", "")
    c.risk_analysis = analysis.get("risk_analysis", "")
    db.add(Activity(kind="ai", message=f"AI re-analyzed candidate: {c.name}"))
    db.commit()
    db.refresh(c)
    return to_out(c, include_resume=True)
