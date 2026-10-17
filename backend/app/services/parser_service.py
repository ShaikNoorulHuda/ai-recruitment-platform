"""Resume parsing: extract text from PDF/DOCX and pull structured fields.
Uses OpenAI for extraction when configured, otherwise a robust regex engine."""

import json
import re

from app.services.ai_service import SKILL_BANK, _openai_json


def extract_text(filename: str, data: bytes) -> str:
    name = filename.lower()
    if name.endswith(".pdf"):
        import fitz  # PyMuPDF

        with fitz.open(stream=data, filetype="pdf") as doc:
            return "\n".join(page.get_text() for page in doc)
    if name.endswith(".docx"):
        import io

        from docx import Document

        doc = Document(io.BytesIO(data))
        parts = [p.text for p in doc.paragraphs]
        for table in doc.tables:
            for row in table.rows:
                parts.extend(cell.text for cell in row.cells)
        return "\n".join(parts)
    if name.endswith(".txt"):
        return data.decode("utf-8", errors="ignore")
    raise ValueError("Unsupported file type. Upload PDF, DOCX, or TXT.")


EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s.-]?)?(?:\(\d{2,4}\)[\s.-]?)?\d{3,4}[\s.-]?\d{3,4}(?:[\s.-]?\d{2,4})?")
GITHUB_RE = re.compile(r"(?:https?://)?(?:www\.)?github\.com/([\w.-]+)", re.I)
LINKEDIN_RE = re.compile(r"(?:https?://)?(?:www\.)?linkedin\.com/in/([\w.-]+)", re.I)
URL_RE = re.compile(r"https?://[^\s)>\]]+", re.I)
YEARS_RE = re.compile(r"(\d{1,2})\+?\s*(?:years?|yrs?)(?:\s+of)?\s+(?:professional\s+)?experience", re.I)
YEAR_RANGE_RE = re.compile(r"(19|20)\d{2}\s*[-–—to]+\s*((?:19|20)\d{2}|present|current|now)", re.I)

SECTION_HEADERS = {
    "experience": ["experience", "employment", "work history", "professional experience"],
    "education": ["education", "academic"],
    "skills": ["skills", "technical skills", "technologies", "core competencies"],
    "projects": ["projects", "personal projects", "side projects"],
    "certificates": ["certifications", "certificates", "licenses"],
    "languages": ["languages"],
}

HUMAN_LANGUAGES = [
    "English", "German", "French", "Spanish", "Italian", "Portuguese", "Dutch",
    "Arabic", "Hindi", "Urdu", "Tamil", "Malayalam", "Mandarin", "Chinese",
    "Japanese", "Korean", "Russian", "Turkish", "Polish",
]

DEGREE_RE = re.compile(
    r"(Ph\.?D|Doctor(?:ate)?|M\.?Sc|Master(?:'?s)?|MBA|B\.?Sc|Bachelor(?:'?s)?|B\.?Tech|M\.?Tech|B\.?E\b|M\.?E\b|Diploma)[^,\n]{0,80}",
    re.I,
)

VISA_RE = re.compile(
    r"(?:visa|work\s+(?:permit|authorization)|citizen(?:ship)?|green\s*card|H1B|H-1B|EU\s+Blue\s*Card|sponsorship)[^.\n]{0,60}",
    re.I,
)


def _split_sections(text: str) -> dict[str, str]:
    lines = text.split("\n")
    sections: dict[str, list[str]] = {"header": []}
    current = "header"
    for line in lines:
        stripped = line.strip().lower().rstrip(":")
        matched = None
        if 0 < len(stripped) < 40:
            for key, aliases in SECTION_HEADERS.items():
                if any(stripped == a or stripped.startswith(a) for a in aliases):
                    matched = key
                    break
        if matched:
            current = matched
            sections.setdefault(current, [])
        else:
            sections.setdefault(current, []).append(line)
    return {k: "\n".join(v) for k, v in sections.items()}


def _guess_name(text: str, email: str) -> str:
    for line in text.split("\n")[:10]:
        line = line.strip()
        if not line or "@" in line or any(c.isdigit() for c in line):
            continue
        words = line.split()
        if 1 < len(words) <= 4 and all(w[0].isupper() for w in words if w[0].isalpha()):
            lower = line.lower()
            if not any(k in lower for k in ["resume", "curriculum", "cv", "engineer", "developer", "manager", "analyst", "profile"]):
                return line
    if email:
        base = email.split("@")[0]
        parts = re.split(r"[._-]+", base)
        return " ".join(p.capitalize() for p in parts if p and not p.isdigit()) or "Unknown Candidate"
    return "Unknown Candidate"


def _guess_title(text: str) -> str:
    titles = re.findall(
        r"\b((?:Senior|Junior|Lead|Staff|Principal)?\s*(?:Software|Data|Machine Learning|ML|DevOps|Cloud|Frontend|Backend|Full[- ]?Stack|QA|Product|Project|Security)\s+(?:Engineer|Developer|Scientist|Analyst|Architect|Manager|Designer))\b",
        text,
        re.I,
    )
    return titles[0].strip().title() if titles else ""


def _parse_experience(section: str) -> list[dict]:
    items = []
    blocks = re.split(r"\n\s*\n", section)
    for block in blocks:
        block = block.strip()
        if len(block) < 20:
            continue
        rng = YEAR_RANGE_RE.search(block)
        lines = [l.strip() for l in block.split("\n") if l.strip()]
        if not lines:
            continue
        title_line = lines[0]
        company = ""
        m = re.search(r"(?:at|@)\s+([A-Z][\w&. -]{2,40})", title_line)
        if m:
            company = m.group(1).strip()
        elif len(lines) > 1 and len(lines[1]) < 60:
            company = lines[1]
        items.append({
            "title": title_line[:80],
            "company": company[:60],
            "start": rng.group(0).split("-")[0].strip() if rng else "",
            "end": (rng.group(2) if rng else "").strip(),
            "description": " ".join(lines[1:])[:400],
        })
        if len(items) >= 6:
            break
    return items


def parse_resume(filename: str, text: str) -> dict:
    """Extract structured candidate data from resume text."""
    system = (
        "You are a resume parser. Return JSON with keys: name, email, phone, "
        "location, current_title, current_employer, years_experience (number), "
        "skills (list), experience (list of {title, company, start, end, "
        "description}), education (list of {degree, school, year}), projects "
        "(list of {name, description}), certificates (list), languages (list), "
        "github, linkedin, portfolio, visa_status."
    )
    result = _openai_json(system, text[:8000])
    if result and result.get("name"):
        result.setdefault("years_experience", 0)
        return result

    sections = _split_sections(text)
    email_m = EMAIL_RE.search(text)
    email = email_m.group(0) if email_m else ""
    phone = ""
    for line in text.split("\n")[:25]:
        pm = PHONE_RE.search(line)
        if pm and sum(c.isdigit() for c in pm.group(0)) >= 8:
            phone = pm.group(0).strip()
            break

    gh = GITHUB_RE.search(text)
    li = LINKEDIN_RE.search(text)
    urls = [u for u in URL_RE.findall(text) if "github.com" not in u and "linkedin.com" not in u]

    skills_text = sections.get("skills", "") or text
    skills = [s for s in SKILL_BANK if re.search(rf"(?<![\w+#]){re.escape(s)}(?![\w+#])", skills_text, re.I)]
    if len(skills) < 3:
        skills = list(dict.fromkeys(skills + [s for s in SKILL_BANK if re.search(rf"(?<![\w+#]){re.escape(s)}(?![\w+#])", text, re.I)]))

    years = 0.0
    ym = YEARS_RE.search(text)
    if ym:
        years = float(ym.group(1))
    else:
        year_matches = [int(m.group(0)[:4]) for m in YEAR_RANGE_RE.finditer(text)]
        if year_matches:
            years = max(0, 2026 - min(year_matches))

    education = []
    edu_source = sections.get("education", "") or text
    for m in DEGREE_RE.finditer(edu_source):
        entry = m.group(0).strip()
        year_m = re.search(r"(19|20)\d{2}", edu_source[m.end():m.end() + 120])
        school_m = re.search(r"(?:University|Institute|College|School)[\w ,.-]{0,50}", edu_source[max(0, m.start() - 100):m.end() + 150])
        education.append({
            "degree": entry[:90],
            "school": school_m.group(0).strip()[:80] if school_m else "",
            "year": year_m.group(0) if year_m else "",
        })
        if len(education) >= 3:
            break

    experience = _parse_experience(sections.get("experience", ""))
    current_title = (experience[0]["title"] if experience else "") or _guess_title(text)
    current_employer = experience[0]["company"] if experience else ""

    projects = []
    for block in re.split(r"\n\s*\n", sections.get("projects", "")):
        block = block.strip()
        if len(block) < 15:
            continue
        lines = [l.strip() for l in block.split("\n") if l.strip()]
        projects.append({"name": lines[0][:70], "description": " ".join(lines[1:])[:300]})
        if len(projects) >= 5:
            break

    certificates = []
    for line in sections.get("certificates", "").split("\n"):
        line = line.strip("•- \t")
        if 5 < len(line) < 100:
            certificates.append(line)
        if len(certificates) >= 5:
            break

    lang_source = sections.get("languages", "") or text
    languages = [l for l in HUMAN_LANGUAGES if re.search(rf"\b{l}\b", lang_source)]

    visa_m = VISA_RE.search(text)

    return {
        "name": _guess_name(text, email),
        "email": email,
        "phone": phone,
        "location": _guess_location(text),
        "current_title": current_title[:80],
        "current_employer": current_employer[:60],
        "years_experience": round(years, 1),
        "skills": skills[:20],
        "experience": experience,
        "education": education,
        "projects": projects,
        "certificates": certificates,
        "languages": languages[:5],
        "github": f"https://github.com/{gh.group(1)}" if gh else "",
        "linkedin": f"https://linkedin.com/in/{li.group(1)}" if li else "",
        "portfolio": urls[0] if urls else "",
        "visa_status": visa_m.group(0).strip()[:80] if visa_m else "",
    }


CITY_RE = re.compile(
    r"\b(Berlin|Munich|Hamburg|Frankfurt|London|Manchester|Paris|Amsterdam|Dublin|Madrid|Barcelona|Lisbon|Zurich|Vienna|Stockholm|Copenhagen|Warsaw|Prague|New York|San Francisco|Seattle|Austin|Boston|Chicago|Los Angeles|Toronto|Vancouver|Dubai|Abu Dhabi|Riyadh|Doha|Singapore|Sydney|Melbourne|Bangalore|Bengaluru|Mumbai|Delhi|Hyderabad|Chennai|Pune|Lahore|Karachi|Islamabad|Cairo|Nairobi|Remote)\b",
    re.I,
)


def _guess_location(text: str) -> str:
    m = CITY_RE.search(text[:1500]) or CITY_RE.search(text)
    return m.group(0).title() if m else ""
