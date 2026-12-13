"""Step 9: saved screening runs (history). Every query is limited to the signed-in user's own runs."""
from ..extensions import db
from ..models import ScreeningRun
from ..utils.errors import NotFoundError


def save_run(owner_id: int, job, resume_id: int, details: dict) -> ScreeningRun:
    snapshot = dict(details)
    snapshot["job_title"] = job.title
    snapshot["job_company"] = job.company
    run = ScreeningRun(owner_id=owner_id, job_description_id=job.id, resume_id=resume_id,
                       overall_score=details["overall_score"], snapshot=snapshot)
    db.session.add(run)
    db.session.flush()  # gives the run an id before the commit
    return run


def list_runs(owner) -> list[dict]:
    rows = db.session.execute(
        db.select(ScreeningRun).where(ScreeningRun.owner_id == owner.id)
        .order_by(ScreeningRun.created_at.desc(), ScreeningRun.id.desc())
    ).scalars()
    return [{
        "id": run.id,
        "job_title": run.snapshot.get("job_title"),
        "candidate_name": run.snapshot.get("candidate_name"),
        "overall_score": run.overall_score,
        "created_at": run.created_at.isoformat() if run.created_at else None,
    } for run in rows]


def get_owned_run(owner, run_id: int) -> ScreeningRun:
    run = db.session.execute(
        db.select(ScreeningRun).where(ScreeningRun.id == run_id, ScreeningRun.owner_id == owner.id)
    ).scalar_one_or_none()
    if run is None:
        raise NotFoundError("Screening record not found.")
    return run
