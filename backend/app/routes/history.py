from io import BytesIO

from flask import Blueprint, jsonify, send_file
from flask_jwt_extended import jwt_required

from ..services import history_service, report_generator
from ..utils.decorators import get_current_user

history_bp = Blueprint("history", __name__)


@history_bp.get("")
@jwt_required()
def list_mine():
    return jsonify(runs=history_service.list_runs(get_current_user()))


@history_bp.get("/<int:run_id>")
@jwt_required()
def get_one(run_id: int):
    run = history_service.get_owned_run(get_current_user(), run_id)
    return jsonify(run={"id": run.id, "created_at": run.created_at.isoformat(), **run.snapshot})


@history_bp.get("/<int:run_id>/report.pdf")
@jwt_required()
def report(run_id: int):
    run = history_service.get_owned_run(get_current_user(), run_id)
    pdf = report_generator.build_report(run.snapshot, run.created_at.strftime("%d %b %Y, %H:%M"))
    return send_file(BytesIO(pdf), mimetype="application/pdf", as_attachment=True,
                     download_name=f"talentiq-report-{run.id}.pdf")
