"""Application factory."""
import os

from flask import Flask
from werkzeug.middleware.proxy_fix import ProxyFix

from .config import config_by_name
from .extensions import cors, db, jwt, migrate
from .utils.errors import register_error_handlers
from .utils.jwt_handlers import register_jwt_handlers
from .utils.security import configure_logging, register_security_headers


def create_app(config_name: str | None = None) -> Flask:
    config_name = config_name or os.environ.get("FLASK_CONFIG", "development")
    if config_name not in config_by_name:
        raise ValueError(f"Unknown config '{config_name}'. Options: {', '.join(config_by_name)}")

    config_class = config_by_name[config_name]
    if hasattr(config_class, "validate"):
        config_class.validate()

    configure_logging()

    app = Flask(__name__)
    app.config.from_object(config_class)
    if config_name == "production":
        app.config["SQLALCHEMY_ENGINE_OPTIONS"] = config_class.engine_options()

    if app.config.get("TRUST_PROXY"):
        # Trust one proxy hop so request.scheme and client IPs are correct behind Render.
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    # Bearer tokens are sent in headers, so cookies are not needed and credentials stay off.
    cors.init_app(
        app,
        resources={r"/api/*": {
            "origins": app.config["CORS_ORIGINS"],
            "allow_headers": ["Authorization", "Content-Type"],
            "methods": ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
            "supports_credentials": False,
            "max_age": 600,
        }},
    )

    # Import models so SQLAlchemy and Flask-Migrate see every table.
    from . import models  # noqa: F401

    register_jwt_handlers(jwt)
    register_error_handlers(app)
    register_security_headers(app)

    from .routes import register_blueprints

    register_blueprints(app)
    return app
