"""V1.1 AI services: candidate comparison and deep resume insights.

Follows the same pattern as ai_service: try OpenAI when a key is configured,
otherwise fall back to a deterministic local engine so everything works
out of the box.
"""

import json
import re
from datetime import datetime

from app.services.ai_service import ROLE_PROFILES, DEFAULT_PROFILE, _openai_json, compute_match

LEADERSHIP_HINTS = ["lead", "manager", "head", "principal", "staff", "director", "mentor", "founder"]
COMMUNICATION_HINTS = ["presentation", "stakeholder", "communication", "documentation", "public speaking", "writing"]


def _years_span(exp: list[dict]) -> list[tuple[str, str, str, str]]:
    """Normalized (title, company, start, end) tuples, oldest first."""
    rows = []
    for e in exp:
        if isinstance(e, dict):
            rows.append((e.get("title", ""), e.get("company", ""), str(e.get("start", "")), str(e.get("end", ""))))
    return list(reversed(rows))


def _salary_band(candidate: dict) -> tuple[int, int]:
    """Recommend a salary band from role profile + seniority."""
    title = (candidate.get("current_title") or "").lower()
    profile = DEFAULT_PROFILE
    for key, p in ROLE_PROFILES.items():
        if key in title:
            profile = p
            break
    years = candidate.get("years_experience", 0) or 0
    factor = 1.25 if years >= 8 else (1.0 if years >= 4 else 0.78)
    lo = int(profile["salary"][0] * factor // 1000 * 1000)
    hi = int(profile["salary"][1] * factor // 1000 * 1000)
    return lo, hi


def _clamp(v: float) -> int:
    return int(max(5, min(100, round(v))))


def candidate_insights(candidate: dict, resume_text: str) -> dict:
    """Deep AI insights for a single candidate (v1.1 feature 2)."""
    system = (
        "You are an expert talent analyst. Given a candidate profile and resume text, "
        "return JSON with keys: executive_summary (3 sentences), career_timeline "
        "(list of {period, title, company, note}), promotion_pattern (1-2 sentences), "
        "leadership_score (0-100), technical_score (0-100), communication_score (0-100), "
        "learning_potential (0-100), career_stability (0-100), red_flags (list of strings, "
        "may be empty), growth_prediction (2 sentences)."
    )
    payload = json.dumps({"profile": candidate, "resume": resume_text[:6000]})
    result = _openai_json(system, payload)
    if result and result.get("executive_summary"):
        return result

    # ---- Local deterministic engine ----
    name = candidate.get("name", "The candidate")
    years = candidate.get("years_experience", 0) or 0
    skills = candidate.get("skills", [])
    exp = candidate.get("experience", [])
    education = candidate.get("education", [])
    certs = candidate.get("certificates", [])
    projects = candidate.get("projects", [])
    blob = " ".join([resume_text or "", json.dumps(exp), json.dumps(projects)]).lower()

    timeline = [
        {
            "period": f"{start or '—'} – {end or 'Present'}",
            "title": title or "Role",
            "company": company or "",
            "note": "",
        }
        for title, company, start, end in _years_span(exp)
    ]
    for e in education:
        if isinstance(e, dict) and e.get("degree"):
            timeline.insert(0, {
                "period": str(e.get("year", "")),
                "title": e.get("degree", ""),
                "company": e.get("school", ""),
                "note": "Education",
            })

    n_roles = len([e for e in exp if isinstance(e, dict)])
    avg_tenure = years / n_roles if n_roles else years
    titles = " ".join(e.get("title", "") for e in exp if isinstance(e, dict)).lower()

    upward = any(h in titles for h in ["senior", "lead", "head", "principal", "staff"])
    promotion_pattern = (
        f"Career shows {'clear upward movement into senior scope' if upward else 'steady lateral growth'} "
        f"across {n_roles or 1} role{'s' if n_roles != 1 else ''} with an average tenure of "
        f"{avg_tenure:.1f} years."
    )

    leadership = _clamp(30 + sum(12 for h in LEADERSHIP_HINTS if h in blob or h in titles) + (years * 2))
    technical = _clamp(35 + len(skills) * 5 + (10 if certs else 0) + (8 if projects else 0))
    communication = _clamp(45 + sum(10 for h in COMMUNICATION_HINTS if h in blob) + (10 if candidate.get("languages") else 0))
    learning = _clamp(90 - years * 2.5 + len(skills) * 1.5 + (8 if certs else 0))
    stability = _clamp(40 + avg_tenure * 18 - (10 if n_roles >= 5 and avg_tenure < 1.5 else 0))

    red_flags: list[str] = []
    if n_roles >= 4 and avg_tenure < 1.5:
        red_flags.append(f"Frequent job changes: {n_roles} roles with ~{avg_tenure:.1f} yr average tenure")
    if not education:
        red_flags.append("No formal education listed on the resume")
    if years >= 6 and not upward:
        red_flags.append("No title progression despite significant experience")
    if not candidate.get("email") and not candidate.get("phone"):
        red_flags.append("Missing contact details")

    growth = (
        f"With current momentum, {name.split()[0]} is on track for "
        f"{'a staff/lead position within 1-2 years' if upward and years >= 6 else ('a senior role within 2-3 years' if years >= 3 else 'rapid growth into a mid-level role given structured mentorship')}. "
        f"Investing in {'leadership scope' if technical > leadership else 'deeper technical specialisation'} would compound their trajectory fastest."
    )

    return {
        "executive_summary": (
            f"{name} brings {years:.0f} years of experience with a "
            f"{'strong' if technical >= 70 else 'developing'} technical foundation across {', '.join(skills[:3]) or 'their stack'}. "
            f"{promotion_pattern} "
            f"Overall profile risk is {'low' if not red_flags else 'moderate'} and the candidate is "
            f"{'well suited to senior scope now' if years >= 6 else 'a solid pipeline investment'}."
        ),
        "career_timeline": timeline,
        "promotion_pattern": promotion_pattern,
        "leadership_score": leadership,
        "technical_score": technical,
        "communication_score": communication,
        "learning_potential": learning,
        "career_stability": stability,
        "red_flags": red_flags,
        "growth_prediction": growth,
    }


def compare_candidates(candidates: list[dict], job: dict | None) -> dict:
    """Side-by-side comparison of up to five candidates (v1.1 feature 1)."""
    rows = []
    for c in candidates:
        match = compute_match(c, job) if job else None
        required = [s.lower() for s in (job or {}).get("required_skills", [])]
        cand_skills = {s.lower() for s in c.get("skills", [])}
        missing = [
            s for s in (job or {}).get("required_skills", [])
            if not any(s.lower() in cs or cs in s.lower() for cs in cand_skills)
        ]
        lo, hi = _salary_band(c)
        score = match["match_score"] if match else min(95, 40 + c.get("years_experience", 0) * 5 + len(c.get("skills", [])) * 2)
        recommendation = (
            "Strong hire" if score >= 85 else
            "Hire" if score >= 70 else
            "Interview further" if score >= 55 else
            "Hold"
        )
        rows.append({
            "id": c.get("id"),
            "name": c.get("name", ""),
            "current_title": c.get("current_title", ""),
            "years_experience": c.get("years_experience", 0),
            "skills": c.get("skills", []),
            "education": c.get("education", []),
            "certificates": c.get("certificates", []),
            "projects": c.get("projects", []),
            "strengths": c.get("strengths", []),
            "weaknesses": c.get("weaknesses", []),
            "match_score": round(score, 1),
            "skills_match": match["skills_match"] if match else None,
            "experience_match": match["experience_match"] if match else None,
            "education_match": match["education_match"] if match else None,
            "missing_skills": missing[:6],
            "recommended_salary": f"${lo:,} – ${hi:,}",
            "recommendation": recommendation,
        })

    rows.sort(key=lambda r: r["match_score"], reverse=True)
    best = rows[0] if rows else None
    runner = rows[1] if len(rows) > 1 else None

    if best:
        why = []
        if job:
            why.append(f"the highest AI match ({best['match_score']:.0f}%) against {job.get('title', 'the job')}")
        else:
            why.append(f"the strongest overall profile score ({best['match_score']:.0f}%)")
        if not best["missing_skills"]:
            why.append("full coverage of the required skills")
        elif runner and len(best["missing_skills"]) < len(runner["missing_skills"]):
            why.append("the fewest skill gaps in the group")
        if runner and best["years_experience"] >= runner["years_experience"]:
            why.append(f"{best['years_experience']:.0f} years of experience")
        summary = (
            f"**{best['name']}** is the strongest candidate in this comparison, with "
            + ", ".join(why) + ". "
            + (f"{runner['name']} is a close second and worth keeping warm. " if runner and runner['match_score'] >= best['match_score'] - 10 else "")
            + f"Recommended action: move {best['name'].split()[0]} forward "
            + f"({best['recommendation'].lower()}) at an indicative band of {best['recommended_salary']}."
        )
    else:
        summary = "No candidates supplied for comparison."

    return {
        "job": {"id": job.get("id"), "title": job.get("title")} if job else None,
        "candidates": rows,
        "ai_summary": summary,
    }


def match_breakdown(candidate: dict, job: dict) -> dict:
    """V2.0 AI match engine: 10 scored dimensions, each explained, plus an
    overall score and a confidence percentage based on data completeness."""
    base = compute_match(candidate, job)
    skills = candidate.get("skills", [])
    cand_skills = {s.lower() for s in skills}
    required = job.get("required_skills", [])
    blob = " ".join([
        candidate.get("resume_text", ""),
        " ".join(e.get("description", "") for e in candidate.get("experience", []) if isinstance(e, dict)),
    ]).lower()
    titles = " ".join(e.get("title", "") for e in candidate.get("experience", []) if isinstance(e, dict)).lower()
    years = candidate.get("years_experience", 0) or 0

    def hit(s: str) -> bool:
        return any(s.lower() in cs or cs in s.lower() for cs in cand_skills)

    matched = [s for s in required if hit(s)]
    missing = [s for s in required if not hit(s)]

    projects = candidate.get("projects", [])
    certs = candidate.get("certificates", [])
    langs = candidate.get("languages", [])

    projects_score = _clamp(30 + len(projects) * 30)
    comm_score = _clamp(45 + sum(10 for h in COMMUNICATION_HINTS if h in blob) + (10 if len(langs) >= 2 else 0))
    leader_score = _clamp(28 + sum(12 for h in LEADERSHIP_HINTS if h in blob or h in titles) + years * 2)
    cert_score = _clamp(25 + len(certs) * 35)

    # Culture fit proxy: soft-skill keyword overlap + collaboration signals
    soft = " ".join(job.get("soft_skills", [])).lower()
    culture_hits = sum(1 for w in ["collaborat", "communicat", "ownership", "mentor", "team"] if w in blob or w in soft)
    culture_score = _clamp(50 + culture_hits * 9)

    # Location: same city > same country hint > remote job > mismatch
    job_loc = (job.get("location") or "").lower()
    cand_loc = (candidate.get("location") or "").lower()
    if "remote" in job_loc or job.get("work_mode", "").lower() == "remote":
        location_score, location_why = 95, "Role is remote — location is not a constraint."
    elif cand_loc and cand_loc.split(",")[0].strip() in job_loc:
        location_score, location_why = 100, f"Candidate is based in {candidate.get('location')} — same city as the role."
    elif cand_loc:
        location_score, location_why = 60, f"Candidate is in {candidate.get('location')}; role is in {job.get('location')} — relocation or hybrid travel needed."
    else:
        location_score, location_why = 45, "Candidate location unknown — confirm before scheduling onsite stages."

    visa = (candidate.get("visa_status") or "").lower()
    if not visa:
        visa_score, visa_why = 55, "No visa status on file — verify right to work."
    elif any(k in visa for k in ["citizen", "permit", "eu", "settled", "green card", "permanent"]):
        visa_score, visa_why = 100, f"Right to work confirmed: {candidate.get('visa_status')}."
    else:
        visa_score, visa_why = 65, f"Visa status '{candidate.get('visa_status')}' may need sponsorship review."

    dims = [
        {"dimension": "Technical Skills", "score": base["skills_match"],
         "explanation": f"Matches {len(matched)}/{len(required) or 0} required skills"
                        + (f" ({', '.join(matched[:4])})" if matched else "")
                        + (f"; missing {', '.join(missing[:3])}" if missing else " — full coverage")},
        {"dimension": "Experience", "score": base["experience_match"],
         "explanation": f"{years:.0f} years against a {job.get('seniority', 'Mid')}-level target."},
        {"dimension": "Education", "score": base["education_match"],
         "explanation": ("Highest credential: " + str((candidate.get("education") or [{}])[0].get("degree", ""))) if candidate.get("education") else "No formal education listed."},
        {"dimension": "Projects", "score": projects_score,
         "explanation": f"{len(projects)} documented project(s) beyond day-to-day work." if projects else "No side projects documented."},
        {"dimension": "Communication", "score": comm_score,
         "explanation": "Communication signals found in resume text." if comm_score > 55 else "Limited written communication evidence — probe in interview."},
        {"dimension": "Leadership", "score": leader_score,
         "explanation": "Leadership scope evident from titles/resume." if leader_score >= 60 else "No formal leadership scope yet."},
        {"dimension": "Certifications", "score": cert_score,
         "explanation": f"{len(certs)} relevant certification(s): {', '.join(certs[:2])}" if certs else "No certifications listed."},
        {"dimension": "Culture Fit", "score": culture_score,
         "explanation": "Collaboration and ownership signals align with the role's soft-skill profile." if culture_score >= 60 else "Few culture signals in the resume — assess in the behavioural round."},
        {"dimension": "Location", "score": location_score, "explanation": location_why},
        {"dimension": "Visa Status", "score": visa_score, "explanation": visa_why},
    ]

    weights = [0.28, 0.16, 0.08, 0.07, 0.08, 0.07, 0.05, 0.08, 0.07, 0.06]
    overall = round(sum(d["score"] * w for d, w in zip(dims, weights)), 1)

    # Confidence: how complete the underlying data is
    completeness = [
        bool(skills), bool(candidate.get("experience")), bool(candidate.get("education")),
        bool(candidate.get("resume_text")), bool(candidate.get("location")),
        bool(candidate.get("visa_status")), bool(required),
    ]
    confidence = round(sum(completeness) / len(completeness) * 100)

    return {
        "overall_score": overall,
        "confidence": confidence,
        "dimensions": dims,
        "summary": (
            f"{candidate.get('name', 'Candidate')} scores {overall:.0f}% overall for "
            f"{job.get('title', 'the role')} with {confidence}% data confidence. "
            + (f"Strongest area: {max(dims, key=lambda d: d['score'])['dimension'].lower()}. "
               f"Weakest area: {min(dims, key=lambda d: d['score'])['dimension'].lower()}.")
        ),
    }


# v2.0 semantic expansion: common aliases → canonical skill names
SKILL_SYNONYMS = {
    "ml": "Machine Learning", "ai": "Machine Learning", "js": "JavaScript",
    "ts": "TypeScript", "k8s": "Kubernetes", "postgres": "PostgreSQL",
    "gcp": "GCP", "reactjs": "React", "nodejs": "Node.js", "node": "Node.js",
    "data engineering": "Data Engineering", "front end": "React", "back end": "REST",
}


def parse_search_query(query: str, known_skills: list[str]) -> dict:
    """Natural-language candidate search → structured filters (v1.1, expanded in v2.0)."""
    lower = query.lower()
    filters: dict = {
        "skills": [], "location": "", "min_years": 0.0, "max_years": 0.0,
        "seniority": "", "keywords": [],
        # v2.0
        "stage": "", "available": False,
    }

    for s in known_skills:
        if re.search(rf"\b{re.escape(s.lower())}\b", lower):
            filters["skills"].append(s)
    for alias, canonical in SKILL_SYNONYMS.items():
        if re.search(rf"\b{re.escape(alias)}\b", lower) and canonical not in filters["skills"]:
            filters["skills"].append(canonical)

    if any(k in lower for k in ["rejected", "we rejected", "turned down"]):
        filters["stage"] = "Rejected"
    if any(k in lower for k in ["available immediately", "available now", "immediately available", "free now"]):
        filters["available"] = True

    if "senior" in lower:
        filters["seniority"] = "senior"
        filters["min_years"] = 6.0
    elif "junior" in lower or "graduate" in lower or "entry" in lower:
        filters["seniority"] = "junior"
        filters["max_years"] = 3.0
    elif "mid" in lower:
        filters["seniority"] = "mid"
        filters["min_years"] = 3.0

    m = re.search(r"(\d+)\+?\s*(?:years|yrs)", lower)
    if m:
        filters["min_years"] = float(m.group(1))

    m = re.search(r"\bin\s+([a-zA-Z][a-zA-Z .-]{2,30}?)(?:\s+with|\s+and|[,.]|$)", query, re.I)
    if m:
        loc = m.group(1).strip()
        if loc.lower() not in {"production", "progress", "a team", "the team"}:
            filters["location"] = loc

    stop = {"find", "show", "me", "candidates", "with", "and", "the", "who", "know", "have", "has", "all", "any", "engineers", "engineer", "developers", "developer"}
    filters["keywords"] = [w for w in re.sub(r"[^a-zA-Z0-9+# ]", " ", query).split() if w.lower() not in stop and len(w) > 2][:6]
    return filters


def build_notifications(db_stats: dict) -> list[dict]:
    """Derive smart notifications from current data (v1.1 feature 5).

    db_stats keys: new_candidates [(id, name, created_at)], interviews_soon
    [(id, title, candidate, when)], offers [(candidate, job)], stale
    [(id, name, days)], feedback [(candidate, interviewer)].
    """
    out: list[dict] = []
    for cid, name, _created in db_stats.get("new_candidates", [])[:3]:
        out.append({
            "kind": "candidate",
            "title": f"New candidate: {name}",
            "body": "Resume parsed and profile ready for review.",
            "link": f"/candidates/{cid}",
        })
    for _iid, title, cand, when in db_stats.get("interviews_soon", [])[:3]:
        when_str = when.strftime("%a %d %b, %H:%M") if isinstance(when, datetime) else str(when)
        out.append({
            "kind": "interview",
            "title": f"Interview soon: {cand}",
            "body": f"{title} · {when_str}",
            "link": "/interviews",
        })
    for cand, job in db_stats.get("offers", [])[:2]:
        out.append({
            "kind": "offer",
            "title": f"Offer stage: {cand}",
            "body": f"{cand} reached Offer for {job}. Prepare the offer letter.",
            "link": "/pipeline",
        })
    for cid, name, days in db_stats.get("stale", [])[:3]:
        out.append({
            "kind": "reminder",
            "title": f"{name} inactive for {days} days",
            "body": "No stage movement recently — consider a follow-up or screening call.",
            "link": f"/candidates/{cid}",
        })
    for cand, interviewer in db_stats.get("feedback", [])[:2]:
        out.append({
            "kind": "feedback",
            "title": f"Feedback logged for {cand}",
            "body": f"{interviewer} completed their interview scorecard.",
            "link": "/interviews",
        })
    return out
