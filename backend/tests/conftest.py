import pytest

from app import create_app
from app.extensions import db
from app.utils.decorators import role_required


@pytest.fixture
def app():
    app = create_app("testing")

    @app.get("/api/test/hr-only")
    @role_required("hr")
    def hr_only():
        return {"ok": True}

    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def register(client, **overrides):
    body = {
        "email": "jane@example.com",
        "password": "Secret123",
        "full_name": "Jane Doe",
        "role": "candidate",
    }
    body.update(overrides)
    return client.post("/api/auth/register", json=body)


def auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def storage_dir_fixture(app, tmp_path):
    app.config["LOCAL_STORAGE_DIR"] = str(tmp_path / "storage")
    return tmp_path / "storage"
