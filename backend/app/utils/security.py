"""Security headers and logging setup applied to every response."""
import logging
import os

from flask import Flask, request


def configure_logging() -> None:
    level = os.environ.get("LOG_LEVEL", "INFO").upper()
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def register_security_headers(app: Flask) -> None:
    @app.after_request
    def add_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        if request.path.startswith("/api/"):
            # API responses can contain personal data. Stop browsers and proxies caching them.
            response.headers["Cache-Control"] = "no-store"
        if app.config.get("HSTS_ENABLED"):
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response
