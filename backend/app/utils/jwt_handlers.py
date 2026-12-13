"""JWT error responses in the same shape as other API errors, plus token revocation checks."""
from datetime import datetime

from flask import jsonify


def register_jwt_handlers(jwt) -> None:
    @jwt.expired_token_loader
    def expired(_header, _payload):
        return jsonify(message="Your session has expired. Please log in again.", code="token_expired"), 401

    @jwt.invalid_token_loader
    def invalid(_reason):
        return jsonify(message="Invalid authentication token.", code="token_invalid"), 401

    @jwt.unauthorized_loader
    def missing(_reason):
        return jsonify(message="Authentication required.", code="authorization_required"), 401

    @jwt.revoked_token_loader
    def revoked(_header, _payload):
        return jsonify(message="This session has been logged out.", code="token_revoked"), 401

    @jwt.token_in_blocklist_loader
    def is_revoked(_header, jwt_payload) -> bool:
        from ..models import TokenBlocklist
        from ..extensions import db

        jti = jwt_payload["jti"]
        return db.session.execute(
            db.select(TokenBlocklist.id).where(TokenBlocklist.jti == jti)
        ).first() is not None
