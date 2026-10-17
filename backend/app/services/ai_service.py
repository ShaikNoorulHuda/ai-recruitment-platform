"""AI service. Uses OpenAI when an API key is configured; otherwise falls back
to a deterministic local engine so the product works end-to-end out of the box."""

import json
import re

from app.core.config import settings

SKILL_BANK = [
    "Python", "Java", "JavaScript", "TypeScript", "React", "Next.js", "Node.js",
    "SQL", "PostgreSQL", "MySQL", "MongoDB", "Redis", "AWS", "Azure", "GCP",
    "Docker", "Kubernetes", "Terraform", "CI/CD", "Git", "Linux", "FastAPI",
    "Django", "Flask", "Spring Boot", "Kafka", "Spark", "Airflow", "dbt",
    "Snowflake", "Databricks", "Machine Learning", "Deep Learning", "NLP",
    "PyTorch", "TensorFlow", "Pandas", "NumPy", "Scikit-learn", "Tableau",
    "Power BI", "Figma", "GraphQL", "REST", "Microservices", "Agile", "Scrum",
    "C++", "C#", "Go", "Rust", "Swift", "Kotlin", "HTML", "CSS", "Tailwind",
    "Vue", "Angular", "Sales", "Marketing", "SEO", "Product Management",
    "Data Engineering", "ETL", "Data Modeling", "Excel", "Jira",
]

ROLE_PROFILES = {
    "data engineer": {
        "department": "Data",
        "required": ["Python", "SQL", "Airflow", "Spark", "ETL", "Data Modeling"],
        "preferred": ["dbt", "Snowflake", "Kafka", "AWS", "Docker"],
        "salary": (110000, 160000),
    },
    "frontend": {
        "department": "Engineering",
        "required": ["React", "TypeScript", "JavaScript", "CSS", "HTML"],
        "preferred": ["Next.js", "Tailwind", "GraphQL", "Figma"],
        "salary": (100000, 150000),
    },
    "backend": {
        "department": "Engineering",
        "required": ["Python", "SQL", "REST", "Microservices", "Docker"],
        "preferred": ["FastAPI", "Kubernetes", "AWS", "Redis", "Kafka"],
        "salary": (105000, 155000),
    },
    "full stack": {
        "department": "Engineering",
        "required": ["React", "TypeScript", "Node.js", "SQL", "REST"],
        "preferred": ["Next.js", "Docker", "AWS", "GraphQL"],
        "salary": (105000, 155000),
    },
    "machine learning": {
        "department": "Data",
        "required": ["Python", "Machine Learning", "PyTorch", "SQL", "NumPy"],
        "preferred": ["Deep Learning", "NLP", "TensorFlow", "AWS", "Docker"],
        "salary": (130000, 190000),
    },
    "devops": {
        "department": "Infrastructure",
        "required": ["Docker", "Kubernetes", "Terraform", "CI/CD", "Linux"],
        "preferred": ["AWS", "Azure", "Python", "Go"],
        "salary": (115000, 165000),
    },
    "product manager": {
        "department": "Product",
        "required": ["Product Management", "Agile", "Jira", "SQL"],
        "preferred": ["Figma", "Scrum", "Tableau"],
        "salary": (120000, 170000),
    },
    "designer": {
        "department": "Design",
        "required": ["Figma", "CSS", "HTML"],
        "preferred": ["Tailwind", "React"],
        "salary": (90000, 135000),
    },
}

DEFAULT_PROFILE = {
    "department": "Engineering",
    "required": ["Python", "SQL", "Git", "REST", "Agile"],
    "preferred": ["Docker", "AWS", "CI/CD"],
    "salary": (95000, 140000),
}

SOFT_SKILLS = [
    "Clear written and verbal communication",
    "Ownership mindset and bias for action",
    "Cross-functional collaboration",
    "Problem decomposition and analytical thinking",
    "Mentorship and knowledge sharing",
]


# Vendor calls are routed through the provider abstraction (app.services.ai).
# These names are kept as stable shims — every existing caller keeps working,
# and the active vendor is switched with the AI_PROVIDER setting alone.
def _openai_json(system: str, user: str) -> dict | None:
    from app.services.ai.providers import get_provider

    return get_provider().json(system, user)


def openai_text(system: str, user: str) -> str | None:
    from app.services.ai.providers import get_provider

    return get_provider().text(system, user)


def _match_profile(text: str) -> tuple[str, dict]:
    lower = text.lower()
    for key, profile in ROLE_PROFILES.items():
        if key in lower:
            return key.title(), profile
    return "Specialist", DEFAULT_PROFILE


def _guess_title(prompt: str) -> str:
    lower = prompt.lower()
    m = re.search(
        r"(?:need|hire|hiring|looking for|searching for|want)\s+(?:an?\s+)?([a-z0-9+#/ .-]{3,60}?)(?:\.|,|$|\bwho\b|\bwith\b|\bfor\b)",
        lower,
    )
    if m:
        title = m.group(1).strip().rstrip(".")
        return " ".join(w.capitalize() if len(w) > 2 else w for w in title.split())
    words = [w for w in re.sub(r"[^a-zA-Z ]", " ", prompt).split() if len(w) > 2]
    return " ".join(words[:4]).title() or "New Role"


def generate_job_description(prompt: str) -> dict:
    """Generate a full structured JD from a short prompt or a pasted JD."""
    system = (
        "You are an expert technical recruiter. Given a hiring need or a raw job "
        "description, return JSON with keys: title, department, seniority, "
        "employment_type, summary (2-3 sentences), responsibilities (list of 6-8 "
        "strings), required_skills (list), preferred_skills (list), soft_skills "
        "(list of 4-5), salary_suggestion (string like '$110,000 - $150,000'), "
        "salary_min (int), salary_max (int), interview_questions (list of 6), "
        "keywords (list of 8-10)."
    )
    result = _openai_json(system, prompt)
    if result and result.get("title"):
        return result

    # Local deterministic fallback
    title = _guess_title(prompt)
    role_name, profile = _match_profile(prompt)
    seniority = "Senior" if "senior" in prompt.lower() else (
        "Junior" if "junior" in prompt.lower() else "Mid"
    )
    factor = 1.2 if seniority == "Senior" else (0.8 if seniority == "Junior" else 1.0)
    smin = int(profile["salary"][0] * factor // 1000 * 1000)
    smax = int(profile["salary"][1] * factor // 1000 * 1000)

    mentioned = [s for s in SKILL_BANK if re.search(rf"\b{re.escape(s)}\b", prompt, re.I)]
    required = list(dict.fromkeys(mentioned + profile["required"]))[:7]
    preferred = [s for s in profile["preferred"] if s not in required][:5]

    return {
        "title": title,
        "department": profile["department"],
        "seniority": seniority,
        "employment_type": "Full-time",
        "summary": (
            f"We are looking for a {seniority.lower()}-level {title} to join our "
            f"{profile['department']} team. You will design, build, and operate "
            f"systems that directly power the business, working closely with "
            f"product, engineering, and stakeholders across the company."
        ),
        "responsibilities": [
            f"Design, build, and maintain core {title.lower()} systems and workflows",
            "Collaborate with product managers and stakeholders to translate business needs into technical solutions",
            f"Write clean, well-tested, production-grade code using {required[0] if required else 'modern tooling'}",
            "Own features end-to-end: design, implementation, rollout, and monitoring",
            "Participate in code reviews and continuously raise the engineering bar",
            "Monitor, troubleshoot, and improve reliability and performance of existing systems",
            "Document architecture decisions and share knowledge with the team",
        ],
        "required_skills": required,
        "preferred_skills": preferred,
        "soft_skills": SOFT_SKILLS[:4],
        "salary_suggestion": f"${smin:,} - ${smax:,}",
        "salary_min": smin,
        "salary_max": smax,
        "interview_questions": [
            f"Walk me through the most complex {title.lower()} project you have shipped. What trade-offs did you make?",
            f"How would you design a system for {('a data pipeline processing 1TB/day' if 'data' in role_name.lower() else 'a high-traffic production service')}?",
            f"Describe your experience with {required[0] if required else 'your core stack'} in a production environment.",
            "Tell me about a time you disagreed with a technical decision. How did you handle it?",
            "How do you approach testing and quality for the systems you own?",
            "What does good on-call / operational ownership look like to you?",
        ],
        "keywords": list(dict.fromkeys(required + preferred + [title, seniority, profile["department"]]))[:10],
    }


def analyze_candidate(candidate: dict, resume_text: str) -> dict:
    """AI summary, strengths, weaknesses, recommended interview, risk analysis."""
    system = (
        "You are an expert recruiter. Given a parsed candidate profile and resume "
        "text, return JSON with keys: ai_summary (3-4 sentences), strengths (list "
        "of 3-5 strings), weaknesses (list of 2-4 strings), recommended_interview "
        "(1-2 sentences), risk_analysis (2-3 sentences)."
    )
    payload = json.dumps({"profile": candidate, "resume": resume_text[:6000]})
    result = _openai_json(system, payload)
    if result and result.get("ai_summary"):
        return result

    skills = candidate.get("skills", [])
    years = candidate.get("years_experience", 0)
    name = candidate.get("name", "The candidate")
    title = candidate.get("current_title") or "professional"
    employer = candidate.get("current_employer") or "their current company"
    top = ", ".join(skills[:4]) if skills else "a broad set of skills"

    level = "senior" if years >= 8 else ("mid-level" if years >= 4 else "early-career")
    strengths = []
    if skills:
        strengths.append(f"Strong technical foundation in {top}")
    if years >= 5:
        strengths.append(f"{years:.0f}+ years of hands-on industry experience")
    if candidate.get("education"):
        strengths.append("Solid formal education background")
    if candidate.get("projects"):
        strengths.append("Demonstrated project delivery beyond day-to-day work")
    if candidate.get("certificates"):
        strengths.append("Holds relevant professional certifications")
    if not strengths:
        strengths = ["Motivated profile with room to grow"]

    weaknesses = []
    if years < 3:
        weaknesses.append("Limited years of professional experience")
    if len(skills) < 5:
        weaknesses.append("Narrow documented skill set; probe breadth in interview")
    if not candidate.get("github") and not candidate.get("portfolio"):
        weaknesses.append("No public portfolio or GitHub to verify work samples")
    if not candidate.get("certificates"):
        weaknesses.append("No certifications listed")
    weaknesses = weaknesses[:3] or ["No major red flags detected from the resume"]

    return {
        "ai_summary": (
            f"{name} is a {level} {title} currently at {employer} with "
            f"{years:.0f} years of experience. Core strengths include {top}. "
            f"The profile shows consistent career progression and hands-on delivery. "
            f"Overall a credible candidate worth advancing to a structured screening."
        ),
        "strengths": strengths[:5],
        "weaknesses": weaknesses,
        "recommended_interview": (
            f"Run a {'system-design heavy technical interview' if years >= 6 else 'hands-on practical exercise plus fundamentals screen'} "
            f"focused on {skills[0] if skills else 'core competencies'}, followed by a behavioural round on ownership and collaboration."
        ),
        "risk_analysis": (
            f"{'Low' if years >= 5 and len(skills) >= 5 else 'Moderate'} risk profile. "
            f"Verify depth of the listed skills with practical questions and check "
            f"references for the most recent role at {employer}."
        ),
    }


def compute_match(candidate: dict, job: dict) -> dict:
    """Deterministic candidate-to-job match scoring."""
    cand_skills = {s.lower() for s in candidate.get("skills", [])}
    required = [s.lower() for s in job.get("required_skills", [])]
    preferred = [s.lower() for s in job.get("preferred_skills", [])]

    def _hit(skill: str) -> bool:
        return any(skill in cs or cs in skill for cs in cand_skills)

    req_hits = sum(1 for s in required if _hit(s))
    pref_hits = sum(1 for s in preferred if _hit(s))
    skills_match = 0.0
    if required:
        skills_match = (req_hits / len(required)) * 80
    if preferred:
        skills_match += (pref_hits / len(preferred)) * 20
    if not required and not preferred:
        skills_match = 50.0
    skills_match = min(100.0, skills_match)

    years = candidate.get("years_experience", 0)
    seniority = (job.get("seniority") or "Mid").lower()
    target = {"junior": 1, "mid": 4, "senior": 8, "lead": 10, "principal": 12}.get(seniority, 4)
    if years >= target:
        experience_match = min(100.0, 85 + (years - target) * 2)
    else:
        experience_match = max(20.0, 85 * (years / target) if target else 50)

    education = candidate.get("education", [])
    education_match = 55.0
    for e in education:
        degree = (e.get("degree", "") if isinstance(e, dict) else str(e)).lower()
        if any(k in degree for k in ["phd", "doctor"]):
            education_match = 100.0
        elif any(k in degree for k in ["master", "msc", "m.s", "mba"]):
            education_match = max(education_match, 92.0)
        elif any(k in degree for k in ["bachelor", "bsc", "b.s", "b.tech", "beng", "engineer"]):
            education_match = max(education_match, 82.0)

    overall = round(skills_match * 0.5 + experience_match * 0.35 + education_match * 0.15, 1)

    matched = [s for s in job.get("required_skills", []) if _hit(s.lower())]
    missing = [s for s in job.get("required_skills", []) if not _hit(s.lower())]
    explanation = (
        f"Matches {req_hits}/{len(required) or 0} required skills"
        + (f" ({', '.join(matched[:4])})" if matched else "")
        + (f"; missing {', '.join(missing[:3])}" if missing else "")
        + f". {years:.0f} yrs experience vs {seniority} target."
    )

    return {
        "match_score": overall,
        "skills_match": round(skills_match, 1),
        "experience_match": round(experience_match, 1),
        "education_match": round(education_match, 1),
        "match_explanation": explanation,
    }


def generate_interview_kit(job: dict, candidate: dict | None, kind: str) -> dict:
    system = (
        "You are an interview designer. Given a job and optional candidate, return "
        "JSON with keys: technical_questions (list of 6), behavioural_questions "
        "(list of 5), scenario_questions (list of 4), rubric (list of objects with "
        "keys 'criterion', 'description', 'weight' where weights sum to 100)."
    )
    payload = json.dumps({"job": job, "candidate": candidate, "kind": kind})
    result = _openai_json(system, payload)
    if result and result.get("technical_questions"):
        return result

    title = job.get("title", "the role")
    skills = job.get("required_skills", []) or ["core skills"]
    cname = (candidate or {}).get("name", "the candidate")
    s0 = skills[0]
    s1 = skills[1] if len(skills) > 1 else s0

    return {
        "technical_questions": [
            f"Explain how you have used {s0} in production. What broke, and how did you fix it?",
            f"Design a solution for a typical {title} problem: outline architecture, data flow, and failure modes.",
            f"How do {s0} and {s1} interact in a real system you have built?",
            f"What performance bottlenecks have you hit with {s1}, and how did you diagnose them?",
            "Describe your testing strategy: unit, integration, and monitoring in production.",
            "Walk through a recent code review comment you gave that changed the outcome of a project.",
        ],
        "behavioural_questions": [
            "Tell me about a time you missed a deadline. What happened and what did you change afterwards?",
            "Describe a conflict with a teammate or stakeholder and how you resolved it.",
            f"Why are you interested in this {title} role specifically?",
            "Give an example of a time you took ownership of a problem outside your job description.",
            "How do you handle receiving critical feedback on your work?",
        ],
        "scenario_questions": [
            f"Production is down and the on-call runbook does not cover the failure. Walk me through your first 30 minutes.",
            f"A stakeholder asks for a feature that conflicts with the current {s0} architecture. What do you do?",
            "You inherit a legacy codebase with no tests and a critical bug. Prioritize your first two weeks.",
            f"Leadership halves your timeline for a {title} project. How do you re-scope?",
        ],
        "rubric": [
            {"criterion": "Technical Depth", "description": f"Demonstrates production-grade knowledge of {', '.join(skills[:3])}", "weight": 35},
            {"criterion": "Problem Solving", "description": "Structures ambiguous problems, reasons about trade-offs", "weight": 25},
            {"criterion": "Communication", "description": "Explains complex topics clearly, listens and adapts", "weight": 20},
            {"criterion": "Ownership", "description": "Evidence of end-to-end delivery and accountability", "weight": 10},
            {"criterion": "Culture Add", "description": f"Collaboration signals relevant to {cname}'s future team", "weight": 10},
        ],
    }
