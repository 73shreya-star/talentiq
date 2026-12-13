"""Input validation for API payloads. Returns cleaned values or raises ValidationError."""
import re

from .errors import ValidationError

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
ROLES = {"hr", "candidate"}


def clean_email(value) -> str:
    if not isinstance(value, str) or len(value) > 255 or not EMAIL_RE.match(value.strip()):
        raise ValidationError("Please enter a valid email address.", details={"email": "Invalid email address."})
    return value.strip().lower()


def check_password(value) -> str:
    problems = []
    if not isinstance(value, str):
        problems.append("Password is required.")
    else:
        if len(value) < 8:
            problems.append("Password must be at least 8 characters.")
        if len(value) > 128:
            problems.append("Password must be at most 128 characters.")
        if not re.search(r"[A-Za-z]", value) or not re.search(r"\d", value):
            problems.append("Password must contain at least one letter and one number.")
    if problems:
        raise ValidationError("Please correct the highlighted fields.", details={"password": problems})
    return value


def validate_registration(payload: dict) -> dict:
    errors: dict[str, str] = {}

    role = payload.get("role")
    if role not in ROLES:
        errors["role"] = "Role must be 'hr' or 'candidate'."

    full_name = payload.get("full_name")
    if not isinstance(full_name, str) or not 2 <= len(full_name.strip()) <= 120:
        errors["full_name"] = "Full name must be between 2 and 120 characters."

    company_name = payload.get("company_name")
    if role == "hr":
        if not isinstance(company_name, str) or not 2 <= len(company_name.strip()) <= 160:
            errors["company_name"] = "Company name is required for recruiter accounts."

    email = None
    try:
        email = clean_email(payload.get("email"))
    except ValidationError as exc:
        errors.update(exc.details)

    password = None
    try:
        password = check_password(payload.get("password"))
    except ValidationError as exc:
        errors.update(exc.details)

    if errors:
        raise ValidationError("Please correct the highlighted fields.", details=errors)

    return {
        "email": email,
        "password": password,
        "full_name": full_name.strip(),
        "role": role,
        "company_name": company_name.strip() if role == "hr" else None,
        "job_title": (payload.get("job_title") or None) if role == "hr" else None,
    }
