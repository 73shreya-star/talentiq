"""Job descriptions and screening runs. Every query is limited to the signed-in user's own records."""


from ..extensions import db
from flask import current_app

from ..models import JobDescription, JobRequirement, Resume, ScreeningResult, UserRole
from ..utils.errors import NotFoundError, ValidationError
from . import history_service, job_analysis, ranking, screening_engine, semantic_similarity, suggestions

MAX_RESUMES_PER_RUN = 50


def _clean_text(value, field, low, high, required=True):
    if value is None or value == "":
        if required:
            raise ValidationError(f"{field} is required.", details={field: "Required."})
        return None
    if not isinstance(value, str):
        raise ValidationError(f"{field} must be text.", details={field: "Must be text."})
    cleaned = value.strip()
    if not low <= len(cleaned) <= high:
        raise ValidationError(
            f"{field} must be between {low} and {high} characters.",
            details={field: f"Must be between {low} and {high} characters."},
        )
    return cleaned


def create_job(owner, payload: dict) -> JobDescription:
    title = _clean_text(payload.get("title"), "title", 2, 160)
    company = _clean_text(payload.get("company"), "company", 2, 160, required=False)
    text = _clean_text(payload.get("text"), "text", 30, 10000)

    extra = payload.get("extra_skills") or []
    if not isinstance(extra, list) or len(extra) > 30:
        raise ValidationError("Extra skills must be a list of up to 30 items.")
    extra_skills = []
    for item in extra:
        if isinstance(item, str) and 1 <= len(item.strip()) <= 60:
            extra_skills.append(item.strip())

    analysis = job_analysis.analyze_job(text, extra_skills)
    job = JobDescription(
        owner_id=owner.id,
        title=title,
        company=company,
        text=text,
        # Matching still uses the combined list until Step 4 changes the scoring.
        required_skills=analysis["required_skills"] + analysis["preferred_skills"],
    )
    db.session.add(job)
    db.session.flush()
    db.session.add(JobRequirement(job_description_id=job.id, analysis=analysis))
    db.session.commit()
    return job


def get_requirements(job: JobDescription) -> dict:
    """Stored analysis, or computed and saved for jobs created before this step."""
    stored = db.session.get(JobRequirement, job.id)
    if stored is not None:
        return stored.analysis
    text_skills = {s.lower() for s in screening_engine.required_skills_from(job.text, [])}
    extras = [s for s in job.required_skills if s.lower() not in text_skills]
    analysis = job_analysis.analyze_job(job.text, extras)
    db.session.add(JobRequirement(job_description_id=job.id, analysis=analysis))
    db.session.commit()
    return analysis


def list_jobs(owner) -> list[JobDescription]:
    return list(
        db.session.execute(
            db.select(JobDescription).where(JobDescription.owner_id == owner.id).order_by(JobDescription.id.desc())
        ).scalars()
    )


def get_owned_job(owner, job_id: int) -> JobDescription:
    job = db.session.execute(
        db.select(JobDescription).where(JobDescription.id == job_id, JobDescription.owner_id == owner.id)
    ).scalar_one_or_none()
    if job is None:
        raise NotFoundError("Job description not found.")
    return job


def run_screening(owner, job_id: int, resume_ids) -> dict:
    job = get_owned_job(owner, job_id)

    if owner.role is UserRole.CANDIDATE and not resume_ids:
        # A candidate checks their own most recent resume without having to pick it.
        latest = db.session.execute(
            db.select(Resume.id).where(Resume.owner_id == owner.id)
            .order_by(Resume.created_at.desc(), Resume.id.desc())
        ).first()
        if latest is None:
            raise ValidationError("Upload your resume first, then check it against a job.", code="no_resume")
        resume_ids = [latest.id]

    if not isinstance(resume_ids, list) or not resume_ids or not all(isinstance(i, int) for i in resume_ids):
        raise ValidationError("Choose at least one resume to screen.", code="no_resumes")
    resume_ids = list(dict.fromkeys(resume_ids))
    if owner.role is UserRole.CANDIDATE and len(resume_ids) > 1:
        raise ValidationError("Job seekers can screen one resume at a time.")
    if len(resume_ids) > MAX_RESUMES_PER_RUN:
        raise ValidationError(f"You can screen up to {MAX_RESUMES_PER_RUN} resumes at once.")

    resumes = {
        r.id: r
        for r in db.session.execute(
            db.select(Resume).where(Resume.id.in_(resume_ids), Resume.owner_id == owner.id)
        ).scalars()
    }

    scored, problems = [], []
    for resume_id in resume_ids:
        resume = resumes.get(resume_id)
        if resume is None:
            problems.append({"resume_id": resume_id, "message": "Resume not found."})
            continue
        if resume.parse_status != "ready" or not resume.parsed_data:
            problems.append({"resume_id": resume_id, "message": "This resume could not be read, so it can't be screened."})
            continue

        details = screening_engine.match_resume(resume.parsed_data, get_requirements(job), job.text)
        details["resume_id"] = resume.id
        details["candidate_name"] = resume.parsed_data["contact"]["name"] or resume.original_filename
        # Step 6: missing skills and suggestions drawn from real gaps. Not part of the score.
        details.update(suggestions.build_suggestions(resume.parsed_data, get_requirements(job), details))
        # Separate component: reported alongside the score, never added to it.
        details["semantic_similarity"] = (
            semantic_similarity.compare(resume.parsed_data, job.text)
            if current_app.config.get("SEMANTIC_ENABLED") else semantic_similarity.disabled()
        )
        _save_result(owner.id, resume.id, job.id, details)
        run = history_service.save_run(owner.id, job, resume.id, details)
        details["run_id"] = run.id
        scored.append(details)

    db.session.commit()
    if owner.role is UserRole.HR:
        from .shortlist_service import get_statuses

        scored = ranking.rank_results(scored)
        statuses = get_statuses(job.id, owner.id)
        for result in scored:
            result["shortlist_status"] = statuses.get(result["resume_id"])
    else:
        scored = _individual_only(scored)
    return {"job": job.to_dict(), "results": scored, "not_screened": problems}


def _individual_only(results: list[dict]) -> list[dict]:
    """Candidates get their own analysis only, with no rank, reason, or comparison."""
    for result in results:
        result.pop("rank", None)
        result.pop("ranking_reason", None)
    return results


def _save_result(owner_id, resume_id, job_id, details) -> None:
    db.session.execute(
        db.delete(ScreeningResult).where(
            ScreeningResult.resume_id == resume_id, ScreeningResult.job_description_id == job_id
        )
    )
    db.session.add(
        ScreeningResult(
            owner_id=owner_id,
            resume_id=resume_id,
            job_description_id=job_id,
            overall_score=details["overall_score"],
            skill_score=details["skill_score"],
            keyword_score=details["keyword_score"],
            ats_score=details["ats_score"],
            details=details,
        )
    )


def list_results(owner, job_id: int) -> list[dict]:
    get_owned_job(owner, job_id)
    rows = db.session.execute(
        db.select(ScreeningResult)
        .where(ScreeningResult.job_description_id == job_id, ScreeningResult.owner_id == owner.id)
    ).scalars()
    results = [{"resume_id": row.resume_id, **row.details} for row in rows]
    if owner.role is UserRole.HR:
        from .shortlist_service import get_statuses

        ranked = ranking.rank_results(results)
        statuses = get_statuses(job_id, owner.id)
        for result in ranked:
            result["shortlist_status"] = statuses.get(result["resume_id"])
        return ranked
    return _individual_only(results)
