import pytest

from app import create_app
from app.config import ProductionConfig
from tests.conftest import register


def test_cors_allows_configured_origin(client):
    response = client.options(
        "/api/auth/login",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST"},
    )
    assert response.headers.get("Access-Control-Allow-Origin") == "http://localhost:5173"


def test_cors_blocks_unknown_origin(client):
    response = client.options(
        "/api/auth/login",
        headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "POST"},
    )
    assert "Access-Control-Allow-Origin" not in response.headers


def test_cors_does_not_allow_credentials(client):
    response = client.options(
        "/api/auth/login",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST"},
    )
    assert "Access-Control-Allow-Credentials" not in response.headers


def test_api_responses_are_not_cacheable(client):
    response = client.get("/api/health")
    assert response.headers["Cache-Control"] == "no-store"


def test_security_headers_present(client):
    response = client.get("/api/health")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"


def test_error_responses_do_not_leak_stack_traces(client):
    response = client.get("/api/does-not-exist")
    body = response.get_json()
    assert response.status_code == 404
    assert "Traceback" not in response.get_data(as_text=True)
    assert set(body) <= {"message", "code"}


def test_production_rejects_insecure_cors(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "x" * 40)
    monkeypatch.setenv("JWT_SECRET_KEY", "y" * 40)
    monkeypatch.setenv("DATABASE_URL", "mysql+pymysql://u:p@h/db")
    monkeypatch.setenv("MYSQL_SSL_CA", "/etc/ssl/ca.pem")
    monkeypatch.setenv("CORS_ORIGINS", "*,http://insecure.example")
    monkeypatch.setenv("S3_BUCKET", "b")
    monkeypatch.setenv("S3_ACCESS_KEY_ID", "k")
    monkeypatch.setenv("S3_SECRET_ACCESS_KEY", "s")
    monkeypatch.setattr(ProductionConfig, "CORS_ORIGINS", ["*", "http://insecure.example"])

    with pytest.raises(RuntimeError, match="must be an explicit https"):
        ProductionConfig.validate()


def test_production_requires_secret_strength(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "short")
    monkeypatch.setenv("JWT_SECRET_KEY", "short")
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        ProductionConfig.validate()


def test_production_refuses_local_storage(monkeypatch):
    monkeypatch.setattr(ProductionConfig, "STORAGE_BACKEND", "local")
    monkeypatch.setattr(ProductionConfig, "CORS_ORIGINS", ["https://talentiq.vercel.app"])
    monkeypatch.setenv("SECRET_KEY", "x" * 40)
    monkeypatch.setenv("JWT_SECRET_KEY", "y" * 40)
    monkeypatch.setenv("DATABASE_URL", "mysql+pymysql://u:p@h/db")
    monkeypatch.setenv("MYSQL_SSL_CA", "/etc/ssl/ca.pem")
    with pytest.raises(RuntimeError, match="STORAGE_BACKEND"):
        ProductionConfig.validate()
