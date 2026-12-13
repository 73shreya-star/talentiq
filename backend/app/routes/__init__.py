from flask import Flask


def register_blueprints(app: Flask) -> None:
    from .auth import auth_bp
    from .health import health_bp
    from .resumes import resumes_bp
    from .jobs import jobs_bp
    from .history import history_bp

    app.register_blueprint(health_bp, url_prefix="/api")
    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(resumes_bp, url_prefix="/api/resumes")
    app.register_blueprint(jobs_bp, url_prefix="/api/jobs")
    app.register_blueprint(history_bp, url_prefix="/api/history")
