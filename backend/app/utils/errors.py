"""Consistent JSON error responses: {"message": str, "code": str, "errors"?: dict}."""
from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException


class AppError(Exception):
    status_code = 400
    code = "bad_request"

    def __init__(self, message: str, *, code: str | None = None, details: dict | None = None):
        super().__init__(message)
        self.message = message
        if code:
            self.code = code
        self.details = details


class ValidationError(AppError):
    status_code = 422
    code = "validation_error"


class AuthenticationError(AppError):
    status_code = 401
    code = "authentication_failed"


class ForbiddenError(AppError):
    status_code = 403
    code = "forbidden"


class NotFoundError(AppError):
    status_code = 404
    code = "not_found"


class ConflictError(AppError):
    status_code = 409
    code = "conflict"


def _body(message: str, code: str, details: dict | None = None) -> dict:
    body = {"message": message, "code": code}
    if details:
        body["errors"] = details
    return body


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(AppError)
    def handle_app_error(err: AppError):
        return jsonify(_body(err.message, err.code, err.details)), err.status_code

    @app.errorhandler(HTTPException)
    def handle_http_error(err: HTTPException):
        code = (err.name or "error").lower().replace(" ", "_")
        return jsonify(_body(err.description or err.name, code)), err.code

    @app.errorhandler(Exception)
    def handle_unexpected(err: Exception):
        # Log the exception type and traceback only. Request bodies are never logged.
        app.logger.exception("Unhandled server error: %s", type(err).__name__)
        return jsonify(_body("Internal server error.", "internal_error")), 500
