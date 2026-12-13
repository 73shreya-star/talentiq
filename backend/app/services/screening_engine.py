"""The shared screening engine (Step 4). HR and candidate portals both call match_resume().

Each component is scored separately from real resume and job data, and shown with its weight.
A component the job or resume can't support is marked not applicable, and its weight is shared
across the components that do apply. Nothing is guessed, and no number is hardcoded.
"""
import re

from . import resume_parser, skill_catalog
from .skill_catalog import CATALOG
from .structured_parser import parse_experience  # noqa: F401  (kept for callers that import it here)

# Base weights before any component is removed as not applicable.
BASE_WEIGHTS = {"required": 0.35, "preferred": 0.10, "experience": 0.25, "projects": 0.15, "ats": 0.15}
LABELS = {
    "required": "Required skills",
    "preferred": "Preferred skills",
    "experience": "Experience",
    "projects": "Project relevance",
    "ats": "ATS readiness",
}
REUPLOAD_NOTE = "This resume was read by an earlier version of the parser. Upload it again to include this."

STOPWORDS = {
    "the", "and", "for", "with", "you", "will", "are", "our", "your", "from", "that", "this", "have", "has",
    "who", "team", "work", "working", "years", "year", "role", "job", "must", "should", "ability", "strong",
    "good", "including", "using", "able", "such", "also", "any", "all", "not", "but", "can", "etc", "new",
    "about", "into", "their", "they", "them", "its", "within", "across", "build", "built", "experience",
}
SKILL_KIND = {skill.name.lower(): skill.kind for skill in CATALOG}


def keywords(text: str) -> set[str]:
    words = re.findall(r"[a-z][a-z+#.]{2,}", text.lower())
    return {word.rstrip(".") for word in words if word not in STOPWORDS and len(word) > 2}


def required_skills_from(job_text: str, extra_skills: list[str]) -> list[str]:
    found = resume_parser.find_skills(job_text)
    combined = found["technical"] + found["soft"]
    seen = {skill.lower() for skill in combined}
    for skill in extra_skills:
        if skill.lower() not in seen:
            combined.append(skill)
            seen.add(skill.lower())
    return combined


def ats_check(parsed: dict) -> dict:
    """Structure checks on the extracted text. It can't see fonts, columns, or tables yet."""
    contact = parsed.get("contact", {})
    sections = set(parsed.get("sections_found", []))
    checks = [
        ("Name found at the top", bool(contact.get("name")), "Put your full name as the first line."),
        ("Email address found", bool(contact.get("email")), "Add a clear email address near the top."),
        ("Phone number found", bool(contact.get("phone")), "Add a phone number near the top."),
        ("Experience section present", "experience" in sections, 'Use a standard heading such as "Experience".'),
        ("Education section present", "education" in sections, 'Use a standard heading such as "Education".'),
        ("Skills section present", "skills" in sections, 'Add a "Skills" section with a clear list.'),
        ("Enough text to read", parsed.get("text_length", 0) >= 300, "The file has very little readable text."),
    ]
    passed = sum(1 for _, ok, _ in checks if ok)
    return {
        "score": round(100 * passed / len(checks), 1),
        "checks": [{"label": label, "passed": ok, "advice": None if ok else advice} for label, ok, advice in checks],
        "limitation": "Checks use extracted text only. Layout, fonts, and tables aren't assessed yet.",
    }


def _component(key, score, reason, details=None):
    return {"key": key, "label": LABELS[key], "score": score, "reason": reason, "details": details or {}}


def _required_component(required, matched, missing):
    if not required:
        return _component("required", None, "The job lists no required skills, so this isn't scored.")
    score = round(100 * len(matched) / len(required), 1)
    return _component("required", score, f"{len(matched)} of {len(required)} required skills found.",
                      {"matched": matched, "missing": missing})


def _preferred_component(preferred, matched, missing):
    if not preferred:
        return _component("preferred", None, "The job lists no preferred skills, so this isn't scored.")
    score = round(100 * len(matched) / len(preferred), 1)
    return _component("preferred", score, f"{len(matched)} of {len(preferred)} preferred skills found.",
                      {"matched": matched, "missing": missing})


def _experience_component(parsed, min_years):
    if min_years is None:
        return _component("experience", None, "The job doesn't state a years requirement, so this isn't scored.")
    if "experience_structured" not in parsed:
        return _component("experience", None, REUPLOAD_NOTE)
    summary = parsed["experience_structured"]["summary"]
    if summary["entries_counted"] == 0:
        return _component("experience", 0.0,
                          "No experience with clear dates was found, so 0 years are counted.",
                          {"required_years": min_years, "counted_years": 0.0})
    years = summary["total_years"]
    score = round(min(100.0, 100 * years / min_years), 1)
    note = " Some dates are approximate." if summary["approximate"] else ""
    return _component("experience", score,
                      f"{years} years counted against {min_years} required.{note}",
                      {"required_years": min_years, "counted_years": years,
                       "unclear_entries": summary["entries_with_unclear_dates"]})


def _projects_component(parsed, technical_job_skills):
    if not technical_job_skills:
        return _component("projects", None, "The job lists no technical skills to check in projects.")
    if "projects_structured" not in parsed:
        return _component("projects", None, REUPLOAD_NOTE)
    projects = parsed["projects_structured"]
    if not projects:
        return _component("projects", 0.0, "No projects section was found, so 0 skills are shown in projects.",
                          {"checked": technical_job_skills, "found_in_projects": []})
    used = {tech.lower() for project in projects for tech in project["technologies"]}
    found = [skill for skill in technical_job_skills if skill.lower() in used]
    score = round(100 * len(found) / len(technical_job_skills), 1)
    return _component("projects", score,
                      f"{len(found)} of {len(technical_job_skills)} technical job skills appear in projects.",
                      {"checked": technical_job_skills, "found_in_projects": found})


def match_resume(parsed: dict, requirements: dict, job_text: str = "") -> dict:
    required = list(requirements.get("required_skills", []))
    required_keys = {s.lower() for s in required}
    preferred = [s for s in requirements.get("preferred_skills", []) if s.lower() not in required_keys]
    min_years = requirements.get("min_years_experience")

    resume_skills = {s.lower() for s in parsed["skills"]["technical"] + parsed["skills"]["soft"]}
    req_matched = [s for s in required if s.lower() in resume_skills]
    req_missing = [s for s in required if s.lower() not in resume_skills]
    pref_matched = [s for s in preferred if s.lower() in resume_skills]
    pref_missing = [s for s in preferred if s.lower() not in resume_skills]

    technical_job_skills = [s for s in required + preferred if SKILL_KIND.get(s.lower()) == "technical"]
    ats = ats_check(parsed)

    components = [
        _required_component(required, req_matched, req_missing),
        _preferred_component(preferred, pref_matched, pref_missing),
        _experience_component(parsed, min_years),
        _projects_component(parsed, technical_job_skills),
        _component("ats", ats["score"], f"{sum(c['passed'] for c in ats['checks'])} of {len(ats['checks'])} structure checks passed."),
    ]

    applicable = [c for c in components if c["score"] is not None]
    total_weight = sum(BASE_WEIGHTS[c["key"]] for c in applicable)
    effective = {c["key"]: BASE_WEIGHTS[c["key"]] / total_weight for c in applicable}
    for component in components:
        weight = effective.get(component["key"], 0.0)
        component["weight_percent"] = round(100 * weight, 1)
        component["contribution"] = round(component["score"] * weight, 1) if component["score"] is not None else 0.0

    overall = round(sum(c["contribution"] for c in components), 1)

    job_keywords = keywords(job_text)
    resume_text = " ".join(
        parsed["experience"] + parsed["projects"] + parsed["education"] + list(resume_skills)
    )
    shared = job_keywords & keywords(resume_text)

    applied = [f"{c['label']} ({c['weight_percent']}%)" for c in components if c["score"] is not None]
    not_applied = [c["label"] for c in components if c["score"] is None]

    return {
        "overall_score": overall,
        "skill_score": components[0]["score"],
        "keyword_score": round(100 * len(shared) / len(job_keywords), 1) if job_keywords else 0.0,
        "ats_score": ats["score"],
        "matched_skills": req_matched + pref_matched,
        "missing_skills": req_missing,
        "missing_preferred": pref_missing,
        "matched_keyword_count": len(shared),
        "job_keyword_count": len(job_keywords),
        "components": components,
        "ats": ats,
        "how_scored": {
            "formula": " + ".join(applied),
            "weights": {key: round(value, 3) for key, value in effective.items()},
            "not_applicable": not_applied,
            "rule": "Each part is scored 0 to 100. Parts that can't be scored are left out, and their weight is "
                    "shared across the others. The overall score is the sum of score × weight.",
        },
        "not_run": [
            "Semantic similarity (not built yet)",
            "AI summary and written suggestions (not built yet)",
        ],
        "decision_note": "This score supports review. It is not an automatic hiring decision.",
    }
