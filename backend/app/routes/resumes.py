from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from ..services import resume_service
from ..utils.decorators import get_current_user

resumes_bp = Blueprint("resumes", __name__)


@resumes_bp.post("")
@jwt_required()
def upload():
    owner = get_current_user()
    files = request.files.getlist("files") + request.files.getlist("file")
    results = resume_service.upload_many(owner, files)
    created = sum(1 for result in results if result["status"] == "created")
    status = 201 if created else 422
    return jsonify(results=results, created=created, failed=len(results) - created), status


@resumes_bp.get("")
@jwt_required()
def list_mine():
    owner = get_current_user()
    resumes = resume_service.list_resumes(owner)
    return jsonify(resumes=[resume.to_dict() for resume in resumes])


@resumes_bp.get("/<int:resume_id>")
@jwt_required()
def get_one(resume_id: int):
    owner = get_current_user()
    return jsonify(resume=resume_service.get_owned_resume(owner, resume_id).to_dict())


@resumes_bp.delete("/<int:resume_id>")
@jwt_required()
def delete_one(resume_id: int):
    owner = get_current_user()
    resume_service.delete_resume(owner, resume_id)
    return jsonify(message="Resume deleted.")
