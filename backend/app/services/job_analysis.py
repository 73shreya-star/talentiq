"""Step 1 of job matching: split a job description into required and preferred skills.

Every classification records the rule that produced it, so the result can be explained.
Nothing is guessed about years of experience: if the text doesn't state a number, the result is None.
"""
import re

from . import resume_parser

REQUIRED_HEADINGS = {
    "requirements", "required", "required skills", "must have", "must-have", "qualifications",
    "minimum qualifications", "essential skills", "what you need", "what we're looking for",
    "what we are looking for", "key requirements",
}
PREFERRED_HEADINGS = {
    "preferred", "preferred qualifications", "preferred skills", "nice to have", "nice-to-have",
    "good to have", "bonus", "bonus points", "plus",
}
PREFERRED_WORDS = re.compile(r"\b(preferred|nice[ -]to[ -]have|good to have|a plus|bonus|desirable|advantage)\b", re.I)
REQUIRED_WORDS = re.compile(r"\b(must|required|essential|mandatory)\b", re.I)
PREFERRED_PREFIX = re.compile(r"^(preferred|nice[ -]to[ -]have|good to have|bonus)\s*[:\-]\s*", re.I)
YEARS_RE = re.compile(r"(\d{1,2})\s*\+?\s*(?:years?|yrs?)", re.I)


def _heading_section(line: str):
    """Return 'required', 'preferred', 'other' for any other heading, or None for a normal line."""
    cleaned = line.strip().rstrip(":").strip().lower()
    if cleaned in REQUIRED_HEADINGS:
        return "required"
    if cleaned in PREFERRED_HEADINGS:
        return "preferred"
    # Any other short line ending in a colon (e.g. "Responsibilities:") is a heading too,
    # so a preferred section doesn't carry on into it.
    if line.strip().endswith(":") and len(cleaned.split()) <= 6:
        return "other"
    if cleaned in {"responsibilities", "about us", "about the role", "benefits", "what you will do", "the role"}:
        return "other"
    return None


def analyze_job(text: str, extra_skills: list[str] | None = None) -> dict:
    required: dict[str, str] = {}   # lowercase name -> display name
    preferred: dict[str, str] = {}
    rules: list[str] = []
    sections_found: set[str] = set()
    section = None
    years_candidates: list[int] = []

    def add(bucket: dict, skill: str):
        bucket.setdefault(skill.lower(), skill)

    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue

        heading = _heading_section(line)
        if heading:
            section = None if heading == "other" else heading
            if heading != "other":
                sections_found.add(heading)
            continue

        prefix = PREFERRED_PREFIX.match(line)
        if prefix:
            section = "preferred"
            sections_found.add("preferred")
            line = line[prefix.end():]

        if "experience" in line.lower():
            years_candidates += [int(n) for n in YEARS_RE.findall(line)]

        skills = resume_parser.find_skills(line)
        found = skills["technical"] + skills["soft"]
        if not found:
            continue

        if section == "preferred":
            bucket, reason = preferred, "listed under a preferred section"
        elif section == "required":
            bucket, reason = required, "listed under a required section"
        elif PREFERRED_WORDS.search(line):
            bucket, reason = preferred, "wording says preferred, nice to have, or a plus"
        elif REQUIRED_WORDS.search(line):
            bucket, reason = required, "wording says must, required, or essential"
        else:
            bucket, reason = required, "no preferred wording, so treated as required"

        for skill in found:
            add(bucket, skill)
            rules.append(f"{skill}: {reason}")

    # Extra skills entered on the form are required unless the text marks them preferred.
    for skill in extra_skills or []:
        if skill.strip():
            add(required, skill.strip())
            rules.append(f"{skill.strip()}: added on the form as an extra required skill")

    # If a skill is both required and preferred, required wins.
    for key in list(preferred):
        if key in required:
            del preferred[key]

    return {
        "required_skills": list(required.values()),
        "preferred_skills": list(preferred.values()),
        "min_years_experience": max(years_candidates) if years_candidates else None,
        "sections_found": sorted(sections_found),
        "rules_applied": rules,
    }
