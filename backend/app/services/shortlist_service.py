"""Item 5: HR shortlist status for each candidate on a job. Only recruiters can set it."""
from ..extensions import db
from ..models import ScreeningResult, ShortlistStatus, UserRole
from ..utils.errors import ForbiddenError, NotFoundError, ValidationError

STATUSES = {"shortlisted", "in_review", "not_selected"}


def get_statuses(job_id: int, owner_id: int) -> dict[int, str]:
    rows = db.session.execute(
        db.select(ShortlistStatus).where(
            ShortlistStatus.job_description_id == job_id, ShortlistStatus.owner_id == owner_id
        )
    ).scalars()
    return {row.resume_id: row.status for row in rows}


def set_status(owner, job_id: int, resume_id: int, status) -> None:
    if owner.role is not UserRole.HR:
        raise ForbiddenError("Only recruiters can set a candidate's status.")
    from .job_service import get_owned_job  # imported here to avoid a circular import

    get_owned_job(owner, job_id)  # someone else's job is reported as not found
    if status is not None and status not in STATUSES:
        raise ValidationError("Status must be shortlisted, in_review, not_selected, or empty to clear it.")

    screened = db.session.execute(
        db.select(ScreeningResult.id).where(
            ScreeningResult.job_description_id == job_id,
            ScreeningResult.resume_id == resume_id,
            ScreeningResult.owner_id == owner.id,
        )
    ).first()
    if screened is None:
        raise NotFoundError("This candidate hasn't been screened for this job yet.")

    existing = db.session.execute(
        db.select(ShortlistStatus).where(
            ShortlistStatus.job_description_id == job_id,
            ShortlistStatus.resume_id == resume_id,
            ShortlistStatus.owner_id == owner.id,
        )
    ).scalar_one_or_none()
    if status is None:
        if existing is not None:
            db.session.delete(existing)
    elif existing is not None:
        existing.status = status
    else:
        db.session.add(ShortlistStatus(owner_id=owner.id, job_description_id=job_id,
                                       resume_id=resume_id, status=status))
    db.session.commit()
