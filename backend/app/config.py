"""Environment-driven configuration. Secrets are read from env vars only, never hard-coded."""
import os
import tempfile
from datetime import timedelta
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parents[1]


def _database_url(default_db_name: str) -> str:
    explicit = os.environ.get("DATABASE_URL")
    if explicit:
        return explicit
    user = os.environ.get("MYSQL_USER", "talentiq")
    password = quote_plus(os.environ.get("MYSQL_PASSWORD", ""))
    host = os.environ.get("MYSQL_HOST", "127.0.0.1")
    port = os.environ.get("MYSQL_PORT", "3306")
    name = os.environ.get("MYSQL_DATABASE", default_db_name)
    return f"mysql+pymysql://{user}:{password}@{host}:{port}/{name}?charset=utf8mb4"


def _mysql_ca_path() -> str | None:
    """Return a CA file path. Accepts MYSQL_SSL_CA (a path) or MYSQL_SSL_CA_PEM (the certificate text)."""
    path = os.environ.get("MYSQL_SSL_CA")
    if path:
        return path
    pem = os.environ.get("MYSQL_SSL_CA_PEM")
    if pem:
        handle = tempfile.NamedTemporaryFile(mode="w", suffix=".pem", delete=False)
        handle.write(pem.replace("\\n", "\n"))
        handle.close()
        os.chmod(handle.name, 0o600)
        return handle.name
    return None


def _production_engine_options() -> dict:
    options: dict = {"pool_pre_ping": True, "pool_recycle": 280}
    ca = _mysql_ca_path()
    if ca:
        # Managed MySQL providers require TLS. Verify the server certificate against the provider's CA.
        options["connect_args"] = {"ssl": {"ca": ca}}
    return options


WINDOWS_TESSERACT_DEFAULT = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


def _tesseract_path():
    """Path to the Tesseract OCR program. Uses TESSERACT_CMD, else the standard Windows install folder, else PATH."""
    explicit = os.environ.get("TESSERACT_CMD")
    if explicit:
        return explicit
    if os.path.exists(WINDOWS_TESSERACT_DEFAULT):
        return WINDOWS_TESSERACT_DEFAULT
    return None


class BaseConfig:
    SECRET_KEY = os.environ.get("SECRET_KEY")
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=int(os.environ.get("JWT_ACCESS_MINUTES", "60")))
    JWT_TOKEN_LOCATION = ["headers"]
    JWT_HEADER_TYPE = "Bearer"

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Whole-request limit for uploads (HR can send up to 50 files). Each file is capped at 10 MB in the service.
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024
    ALLOWED_RESUME_EXTENSIONS = frozenset({"pdf", "docx"})

    # Resume storage. "local" is for development only. Production uses "s3".
    STORAGE_BACKEND = os.environ.get("STORAGE_BACKEND", "local")
    LOCAL_STORAGE_DIR = os.environ.get("LOCAL_STORAGE_DIR", str(BASE_DIR / "uploads"))
    S3_BUCKET = os.environ.get("S3_BUCKET")
    S3_ENDPOINT_URL = os.environ.get("S3_ENDPOINT_URL") or None
    S3_REGION = os.environ.get("S3_REGION", "auto")
    S3_ACCESS_KEY_ID = os.environ.get("S3_ACCESS_KEY_ID")
    S3_SECRET_ACCESS_KEY = os.environ.get("S3_SECRET_ACCESS_KEY")

    CORS_ORIGINS = [o.strip() for o in os.environ.get("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()]

    TRUST_PROXY = False
    HSTS_ENABLED = False

    # Image-only PDFs are read with Tesseract OCR (free, runs locally). None means "look on PATH".
    TESSERACT_CMD = _tesseract_path()

    # Semantic similarity (Sentence Transformers). Runs locally; set SEMANTIC_ENABLED=0 to turn it off.
    SEMANTIC_ENABLED = os.environ.get("SEMANTIC_ENABLED", "1") == "1"

    # Server-side only. Never returned by any endpoint.
    ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY")


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-secret-change-me")
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "dev-only-jwt-secret-change-me")
    SQLALCHEMY_DATABASE_URI = _database_url("talentiq_dev")
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True, "pool_recycle": 280}


class TestingConfig(BaseConfig):
    TESTING = True
    SECRET_KEY = "test-secret-key-that-is-long-enough-for-hmac-sha256"
    JWT_SECRET_KEY = "test-jwt-secret-key-that-is-long-enough-for-hmac-sha256"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    STORAGE_BACKEND = "local"
    SEMANTIC_ENABLED = False  # tests use fake embeddings, and the real model is tested separately


class ProductionConfig(BaseConfig):
    DEBUG = False
    TRUST_PROXY = True      # Render terminates TLS and forwards the scheme in headers
    HSTS_ENABLED = True
    SQLALCHEMY_DATABASE_URI = _database_url("talentiq")
    STORAGE_BACKEND = os.environ.get("STORAGE_BACKEND", "s3")
    CORS_ORIGINS = [o.strip() for o in os.environ.get("CORS_ORIGINS", "").split(",") if o.strip()]

    @classmethod
    def engine_options(cls) -> dict:
        return _production_engine_options()

    @classmethod
    def validate(cls) -> None:
        problems: list[str] = []

        for name in ("SECRET_KEY", "JWT_SECRET_KEY"):
            value = os.environ.get(name, "")
            if len(value) < 32:
                problems.append(f"{name} must be set and at least 32 characters long")

        if not (os.environ.get("DATABASE_URL") or os.environ.get("MYSQL_PASSWORD")):
            problems.append("DATABASE_URL or MYSQL_* settings are required")
        if cls.SQLALCHEMY_DATABASE_URI.startswith("mysql") and not _mysql_ca_path():
            problems.append("MYSQL_SSL_CA or MYSQL_SSL_CA_PEM is required for TLS to MySQL")

        if not cls.CORS_ORIGINS:
            problems.append("CORS_ORIGINS must list the Vercel frontend URL")
        for origin in cls.CORS_ORIGINS:
            if origin == "*" or not origin.startswith("https://"):
                problems.append(f"CORS origin '{origin}' must be an explicit https:// URL")

        if cls.STORAGE_BACKEND != "s3":
            problems.append("STORAGE_BACKEND must be 's3' in production (local disk is not persistent on Render)")
        else:
            for name in ("S3_BUCKET", "S3_ACCESS_KEY_ID", "S3_SECRET_ACCESS_KEY"):
                if not os.environ.get(name):
                    problems.append(f"{name} is required for object storage")

        if problems:
            raise RuntimeError("Invalid production configuration: " + "; ".join(problems))


config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
