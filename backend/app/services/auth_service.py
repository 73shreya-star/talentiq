"""Registration, login, logout and profile updates. Business logic only, no HTTP."""
from datetime import datetime

from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from ..extensions import db
from ..models import CandidateProfile, HRProfile, TokenBlocklist, User, UserRole
from ..utils.errors import AuthenticationError, ConflictError, ValidationError
from ..utils.validators import clean_email, validate_registration


def register_user(payload: dict) -> User:
    data = validate_registration(payload)

    existing = db.session.execute(db.select(User.id).where(User.email == data["email"])).first()
    if existing:
        raise ConflictError("An account with this email already exists.", code="email_taken")

    role = UserRole(data["role"])
    user = User(
        email=data["email"],
        password_hash=generate_password_hash(data["password"]),
        full_name=data["full_name"],
        role=role,
    )
    if role is UserRole.HR:
        user.hr_profile = HRProfile(company_name=data["company_name"], job_title=data["job_title"])
    else:
        user.candidate_profile = CandidateProfile()

    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        # Covers the race where two requests register the same email at once.
        db.session.rollback()
        raise ConflictError("An account with this email already exists.", code="email_taken")
    return user


def authenticate(email, password) -> User:
    if not isinstance(password, str) or not password:
        raise ValidationError("Email and password are required.")
    normalised = clean_email(email)

    user = db.session.execute(db.select(User).where(User.email == normalised)).scalar_one_or_none()
    # Same message for unknown email, wrong password and disabled account, so accounts can't be enumerated.
    if user is None or not check_password_hash(user.password_hash, password) or not user.is_active:
        raise AuthenticationError("Invalid email or password.", code="invalid_credentials")
    return user


def revoke_token(jti: str, expires_at: datetime) -> None:
    db.session.add(TokenBlocklist(jti=jti, expires_at=expires_at.replace(tzinfo=None)))
    db.session.commit()


ROLE_FIELDS = {
    UserRole.CANDIDATE: {"headline", "phone", "location"},
    UserRole.HR: {"company_name", "job_title"},
}
COMMON_FIELDS = {"full_name"}


def update_profile(user: User, payload: dict) -> User:
    allowed = COMMON_FIELDS | ROLE_FIELDS[user.role]
    unknown = set(payload) - allowed
    if unknown:
        raise ValidationError(
            "Some fields cannot be updated.",
            details={field: "Not an editable field for this account." for field in sorted(unknown)},
        )

    if "full_name" in payload:
        name = payload["full_name"]
        if not isinstance(name, str) or not 2 <= len(name.strip()) <= 120:
            raise ValidationError("Full name must be between 2 and 120 characters.", details={"full_name": "Invalid."})
        user.full_name = name.strip()

    profile = user.candidate_profile if user.role is UserRole.CANDIDATE else user.hr_profile
    for field in ROLE_FIELDS[user.role] & set(payload):
        value = payload[field]
        if value is not None and (not isinstance(value, str) or len(value) > 160):
            raise ValidationError("Invalid value.", details={field: "Must be text of up to 160 characters."})
        setattr(profile, field, (value or "").strip() or None)

    if user.role is UserRole.HR and profile.company_name is None:
        raise ValidationError("Company name cannot be empty.", details={"company_name": "Required."})

    db.session.commit()
    return user
