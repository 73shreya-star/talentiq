"""Step 3: structured education, experience, and projects.

Each entry keeps its original line. A field the text doesn't state is returned as None, never guessed.
"""
import re
from datetime import date

from .skill_catalog import match_skills

MONTHS = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
          "jul": 7, "aug": 8, "sep": 9, "sept": 9, "oct": 10, "nov": 11, "dec": 12}
MONTH_NAME = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?"
DATE_PART = rf"(?:{MONTH_NAME}\s+)?(?:19|20)\d{{2}}"
RANGE_RE = re.compile(rf"({DATE_PART})\s*(?:-|–|—|to)\s*({DATE_PART}|Present|Current|Now|Today)", re.IGNORECASE)
YEAR_RE = re.compile(r"\b((?:19|20)\d{2})\b")
BULLET_RE = re.compile(r"^\s*(?:[-•*·–]|\d+[.)])\s*")
DEGREE_RE = re.compile(
    r"\b(B\.?\s?Tech|B\.?\s?E|B\.?\s?Sc|B\.?\s?Com|B\.?\s?A|M\.?\s?Tech|M\.?\s?Sc|M\.?\s?E|M\.?\s?A|MBA|"
    r"Ph\.?\s?D|Bachelor(?:'s)?|Master(?:'s)?|Diploma|Associate|High School)\b",
    re.IGNORECASE,
)


def _parse_date(text: str):
    """'Jan 2020' -> (2020, 1); '2020' -> (2020, None). Returns None when the text isn't a date."""
    year = YEAR_RE.search(text)
    if not year:
        return None
    month_match = re.match(rf"\s*({MONTH_NAME})", text, re.IGNORECASE)
    month = MONTHS.get(month_match.group(1)[:4].lower().rstrip(".")) or MONTHS.get(
        month_match.group(1)[:3].lower()
    ) if month_match else None
    return int(year.group(1)), month


def _duration(start, end_text: str, today: date):
    """Return (years, approximate, is_current). Years is None when it can't be worked out."""
    if start is None:
        return None, False, False
    start_year, start_month = start
    if re.fullmatch(r"Present|Current|Now|Today", end_text, re.IGNORECASE):
        if start_month is None:
            return round(float(today.year - start_year), 1), True, True
        months = (today.year - start_year) * 12 + (today.month - start_month)
        return round(max(months, 0) / 12, 1), False, True
    end = _parse_date(end_text)
    if end is None:
        return None, False, False
    end_year, end_month = end
    if start_month is None or end_month is None:
        return float(end_year - start_year), True, False
    months = (end_year - start_year) * 12 + (end_month - start_month)
    if months < 0:
        return None, False, False
    return round(months / 12, 1), False, False


def parse_education(lines: list[str]) -> list[dict]:
    entries = []
    for raw in lines:
        line = raw.strip()
        degree_match = DEGREE_RE.search(line)
        years = YEAR_RE.findall(line)
        if not degree_match and not years:
            continue

        degree = field = institution = None
        year = int(years[-1]) if years else None

        if degree_match:
            degree = re.sub(r"\s", "", degree_match.group(1))
            after = line[degree_match.end():]
            field_match = re.match(r"\s+(?:in|of)\s+([A-Za-z &]+?)(?=,|\s+(?:from|at)\b|\s+\d{4}|$)", after)
            if field_match:
                field = field_match.group(1).strip()

        # Institution: "... from X" or "... at X" in the same part, else the next comma-separated part.
        parts = [p.strip() for p in line.split(",") if p.strip()]
        for part in parts:
            from_match = re.search(r"\b(?:from|at)\s+(.+)$", part, re.IGNORECASE)
            if from_match and not YEAR_RE.fullmatch(from_match.group(1).strip()):
                institution = YEAR_RE.sub("", from_match.group(1)).strip(" ,")
                break
        if institution is None:
            for part in parts:
                if DEGREE_RE.search(part) or YEAR_RE.fullmatch(part) or (field and field in part):
                    continue
                if re.search(r"\d", part):
                    continue
                institution = part
                break

        entries.append({
            "degree": degree, "field": field, "institution": institution, "year": year, "source_line": line,
        })
    return entries


def parse_experience(lines: list[str], today: date | None = None) -> dict:
    today = today or date.today()
    entries: list[dict] = []
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        if BULLET_RE.match(line) or not (RANGE_RE.search(line) or YEAR_RE.search(line)):
            if entries:
                entries[-1]["details"].append(BULLET_RE.sub("", line))
            continue

        range_match = RANGE_RE.search(line)
        if range_match:
            start = _parse_date(range_match.group(1))
            years, approximate, current = _duration(start, range_match.group(2), today)
            dates_clear = years is not None
            start_text, end_text = range_match.group(1), range_match.group(2)
        else:
            years, approximate, current, dates_clear = None, False, False, False
            start_text, end_text = None, None

        base = RANGE_RE.sub("", re.sub(r"\(.*?\)", "", line))
        base = re.sub(r"\b(?:19|20)\d{2}\b.*$", "", base)
        base = re.sub(r",?\s*\b(?:Spring|Summer|Autumn|Fall|Winter)\s*$", "", base, flags=re.IGNORECASE)
        base = base.strip(" ,-–()")
        if " at " in base:
            title, employer = [p.strip() for p in base.split(" at ", 1)]
        elif "," in base:
            title, employer = [p.strip() for p in base.split(",", 1)]
        else:
            title, employer = base or None, None

        entries.append({
            "title": title or None,
            "employer": employer or None,
            "start": start_text,
            "end": end_text,
            "is_current": current,
            "dates_clear": dates_clear,
            "duration_years": years,
            "approximate": approximate,
            "details": [],
            "source_line": line,
        })

    counted = [e for e in entries if e["duration_years"] is not None]
    summary = {
        "total_years": round(sum(e["duration_years"] for e in counted), 1),
        "entries_counted": len(counted),
        "entries_with_unclear_dates": len(entries) - len(counted),
        "approximate": any(e["approximate"] for e in counted),
    }
    return {"entries": entries, "summary": summary}


def parse_projects(lines: list[str]) -> list[dict]:
    projects = []
    for raw in lines:
        line = BULLET_RE.sub("", raw.strip())
        if not line:
            continue
        name = re.split(r"\s+(?:using|with|built with|in)\s+", line, maxsplit=1, flags=re.IGNORECASE)[0]
        name = name.strip(" :-–")
        technologies = [skill.name for skill in match_skills(line) if skill.kind == "technical"]
        projects.append({"name": name or line, "technologies": technologies, "source_line": line})
    return projects
