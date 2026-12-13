from datetime import datetime, timezone

from flask import Blueprint, jsonify, request
from flask_jwt_extended import create_access_token, get_jwt, jwt_required

from ..services import auth_service
from ..utils.decorators import get_current_user
from ..utils.errors import ValidationError

auth_bp = Blueprint("auth", __name__)


def _json_object() -> dict:
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise ValidationError("Request body must be a JSON object.")
    return payload


def _token_response(user, status: int = 200):
    token = create_access_token(identity=str(user.id), additional_claims={"role": user.role.value})
    return jsonify(access_token=token, token_type="Bearer", user=user.to_dict()), status


@auth_bp.post("/register")
def register():
    user = auth_service.register_user(_json_object())
    return _token_response(user, status=201)


@auth_bp.post("/login")
def login():
    payload = _json_object()
    user = auth_service.authenticate(payload.get("email"), payload.get("password"))
    return _token_response(user)


@auth_bp.post("/logout")
@jwt_required()
def logout():
    claims = get_jwt()
    expires_at = datetime.fromtimestamp(claims["exp"], tz=timezone.utc)
    auth_service.revoke_token(claims["jti"], expires_at)
    return jsonify(message="Logged out successfully.")


@auth_bp.get("/me")
@jwt_required()
def me():
    return jsonify(user=get_current_user().to_dict())


@auth_bp.patch("/me")
@jwt_required()
def update_me():
    user = auth_service.update_profile(get_current_user(), _json_object())
    return jsonify(user=user.to_dict())
