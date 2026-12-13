from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from ..services import job_service, ranking, shortlist_service
from ..utils.decorators import get_current_user
from ..utils.errors import ValidationError

jobs_bp = Blueprint("jobs", __name__)


def _json_object() -> dict:
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise ValidationError("Request body must be a JSON object.")
    return payload


@jobs_bp.post("")
@jwt_required()
def create():
    job = job_service.create_job(get_current_user(), _json_object())
    return jsonify(job=job.to_dict(), requirements=job_service.get_requirements(job)), 201


@jobs_bp.get("")
@jwt_required()
def list_all():
    jobs = job_service.list_jobs(get_current_user())
    return jsonify(jobs=[job.to_dict() for job in jobs])


@jobs_bp.get("/<int:job_id>")
@jwt_required()
def get_one(job_id: int):
    job = job_service.get_owned_job(get_current_user(), job_id)
    return jsonify(job=job.to_dict(), requirements=job_service.get_requirements(job))


@jobs_bp.post("/<int:job_id>/screen")
@jwt_required()
def screen(job_id: int):
    payload = _json_object()
    outcome = job_service.run_screening(get_current_user(), job_id, payload.get("resume_ids"))
    return jsonify(outcome)


@jobs_bp.get("/<int:job_id>/results")
@jwt_required()
def results(job_id: int):
    user = get_current_user()
    listed = job_service.list_results(user, job_id)
    body = {"results": listed}
    if user.role.value == "hr":
        body["comparison"] = ranking.comparison_table(listed) if listed else None
    return jsonify(body)


@jobs_bp.put("/<int:job_id>/candidates/<int:resume_id>/status")
@jwt_required()
def set_candidate_status(job_id: int, resume_id: int):
    payload = _json_object()
    status = payload.get("status")
    shortlist_service.set_status(get_current_user(), job_id, resume_id, status)
    return jsonify(job_id=job_id, resume_id=resume_id, status=status)
