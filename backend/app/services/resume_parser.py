"""Reads resume text and pulls out details using fixed rules.

Rules are deterministic, so results are repeatable and easy to test. Nothing is invented:
a field is returned only when the text contains it, otherwise it is null or empty.
"""
import io
import re
from datetime import date

from docx import Document

from .skill_catalog import match_skills
from .structured_parser import parse_education, parse_experience, parse_projects


class ResumeParseError(Exception):
    """Raised when a file can't be read. The message is shown to the user."""


HEADINGS = {
    "summary": ["summary", "profile", "objective", "about me"],
    "education": ["education", "academic background", "qualifications"],
    "experience": ["experience", "work experience", "employment", "employment history", "professional experience"],
    "projects": ["projects", "project experience", "personal projects"],
    "certifications": ["certifications", "certificates", "licenses"],
    "skills": ["skills", "technical skills", "core competencies", "key skills"],
}

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_CANDIDATE_RE = re.compile(r"\+?\d[\d\s().-]{7,}\d")
DEGREE_RE = re.compile(
    r"\b(B\.?\s?Tech|B\.?\s?E|B\.?\s?Sc|B\.?\s?A|B\.?\s?Com|M\.?\s?Tech|M\.?\s?Sc|M\.?\s?A|M\.?\s?E|MBA|Ph\.?\s?D|"
    r"Bachelor|Master|Diploma|Associate)\b",
    re.IGNORECASE,
)


MAX_OCR_PAGES = 5
OCR_DPI = 300
MIN_TEXT_CHARS = 30


def extract_text(data: bytes, extension: str, tesseract_cmd: str | None = None) -> str:
    if extension == "pdf":
        return _pdf_text(data, tesseract_cmd)
    if extension == "docx":
        return _docx_text(data)
    raise ResumeParseError("Unsupported file type.")


def _pdf_text(data: bytes, tesseract_cmd: str | None = None) -> str:
    import fitz  # PyMuPDF

    try:
        document = fitz.open(stream=data, filetype="pdf")
    except Exception as exc:
        raise ResumeParseError("The PDF could not be opened. It may be damaged.") from exc
    try:
        if document.needs_pass:
            raise ResumeParseError("Password-protected PDFs can't be read. Remove the password and upload again.")
        text = "\n".join(page.get_text() for page in document)
        if len(text.strip()) >= MIN_TEXT_CHARS:
            return text
        # No selectable text: the PDF is a picture of a page, so read it with OCR.
        return _ocr_document(document, tesseract_cmd)
    finally:
        document.close()


def _ocr_document(document, tesseract_cmd: str | None) -> str:
    import io

    import pytesseract
    from PIL import Image, ImageOps

    if tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
    try:
        pytesseract.get_tesseract_version()
    except Exception as exc:
        raise ResumeParseError(
            "This file is an image with no selectable text. Reading images needs the free Tesseract OCR "
            "program, which isn't installed on this computer yet."
        ) from exc

    pages = []
    for index, page in enumerate(document):
        if index >= MAX_OCR_PAGES:
            break
        pixmap = page.get_pixmap(dpi=OCR_DPI)
        # Grayscale with stretched contrast reads more reliably than raw colour scans.
        image = ImageOps.autocontrast(Image.open(io.BytesIO(pixmap.tobytes("png"))).convert("L"))
        # --psm 6: treat the page as a block of text, which suits resumes better than auto-layout.
        pages.append(pytesseract.image_to_string(image, config="--psm 6"))
    return "\n".join(pages)


def _docx_text(data: bytes) -> str:
    try:
        document = Document(io.BytesIO(data))
    except Exception as exc:
        raise ResumeParseError("The Word file could not be opened. It may be damaged.") from exc
    parts = [paragraph.text for paragraph in document.paragraphs]
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                parts.append(cell.text)
    return "\n".join(parts)


def parse_resume(text: str, today: date | None = None) -> dict:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if len("".join(lines)) < 30:
        raise ResumeParseError("No readable text was found. Scanned or image-only files aren't supported yet.")

    sections = _split_sections(lines)
    full_text = "\n".join(lines)

    emails = EMAIL_RE.findall(full_text)
    skills = extract_skill_details(full_text, sections.get("skills", []))
    education = sections.get("education") or _lines_matching(lines, DEGREE_RE)

    result = {
        "contact": {
            "name": _guess_name(lines),
            "email": emails[0] if emails else None,
            "phone": _find_phone(full_text),
        },
        "skills": skills,
        "education": education[:15],
        "experience": sections.get("experience", [])[:30],
        "projects": sections.get("projects", [])[:20],
        "certifications": sections.get("certifications", [])[:15],
        "education_structured": parse_education(education),
        "experience_structured": parse_experience(sections.get("experience", []), today),
        "projects_structured": parse_projects(sections.get("projects", [])),
        "sections_found": sorted(sections.keys()),
        "text_length": len(full_text),
        "warnings": [],
    }

    if not emails:
        result["warnings"].append("No email address was found.")
    if not skills["technical"] and not skills["soft"]:
        result["warnings"].append("No skills from the built-in list were found.")
    if not sections:
        result["warnings"].append("No standard section headings (such as Education or Experience) were found.")
    return result


def find_skills(text: str) -> dict:
    """Public wrapper so other services (job matching) use the same skill list."""
    return _find_skills(text)


def _heading_key(line: str):
    cleaned = line.strip().rstrip(":").strip().lower()
    if len(cleaned) > 40:
        return None
    for key, names in HEADINGS.items():
        if cleaned in names:
            return key
    return None


def _split_sections(lines):
    sections: dict[str, list[str]] = {}
    current = None
    for line in lines:
        key = _heading_key(line)
        if key:
            current = key
            sections.setdefault(key, [])
        elif current:
            sections[current].append(line)
    return {key: value for key, value in sections.items() if value}


def _lines_matching(lines, pattern):
    return [line for line in lines if pattern.search(line)]


def _find_phone(text: str):
    for match in PHONE_CANDIDATE_RE.finditer(text):
        digits = re.sub(r"\D", "", match.group())
        if 10 <= len(digits) <= 13:
            return match.group().strip()
    return None


def _guess_name(lines):
    for line in lines[:5]:
        if "@" in line or any(ch.isdigit() for ch in line) or _heading_key(line):
            continue
        words = line.split()
        if 1 < len(words) <= 4 and all(word[0].isalpha() for word in words):
            return line
    return None


def _find_skills(text: str) -> dict:
    found = match_skills(text)
    return {
        "technical": [skill.name for skill in found if skill.kind == "technical"],
        "soft": [skill.name for skill in found if skill.kind == "soft"],
    }


def extract_skill_details(text: str, skill_lines: list[str]) -> dict:
    """Skills grouped by category, plus skills listed in the Skills section that aren't in the catalogue."""
    found = match_skills(text)
    by_category: dict[str, list[str]] = {}
    for skill in found:
        by_category.setdefault(skill.category, []).append(skill.name)
    return {
        "technical": [skill.name for skill in found if skill.kind == "technical"],
        "soft": [skill.name for skill in found if skill.kind == "soft"],
        "by_category": by_category,
        "unrecognised": _unrecognised_skills(skill_lines),
    }


def _unrecognised_skills(lines: list[str]) -> list[str]:
    """Items from the Skills section that the catalogue doesn't know. Kept and labelled, never dropped."""
    items, seen = [], set()
    for line in lines:
        if ":" in line:
            line = line.split(":", 1)[1]
        for part in re.split(r"[,;|•·/]", line):
            part = part.strip(" -–•\t.")
            if not 2 <= len(part) <= 40 or not part[0].isalnum() or len(part.split()) > 4:
                continue
            if match_skills(part):
                continue
            if part.lower() not in seen:
                seen.add(part.lower())
                items.append(part)
    return items[:20]
