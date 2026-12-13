import io

from reset_demo_data import clear_demo_data


def test_refuses_anything_that_is_not_a_local_sqlite_file(app):
    app.config["SQLALCHEMY_DATABASE_URI"] = "mysql+pymysql://user:pw@hosted.example/db"
    assert clear_demo_data(app, "YES").startswith("Refused")


def test_does_nothing_without_an_explicit_yes(app, tmp_path):
    app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{tmp_path / 'keep.db'}"
    assert clear_demo_data(app, "yes please").startswith("Cancelled")
    assert clear_demo_data(app, "").startswith("Cancelled")


def test_in_memory_test_database_is_left_alone(app):
    assert clear_demo_data(app, "YES").startswith("Nothing to clear")


def test_yes_removes_accounts_and_uploaded_files(tmp_path):
    from app import create_app
    from app.extensions import db
    from app.models import User

    database = tmp_path / "demo.db"
    app = create_app("testing")
    app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{database}"
    app.config["LOCAL_STORAGE_DIR"] = str(tmp_path / "uploads")
    with app.app_context():
        db.engine.dispose()
        db.create_all()
        db.session.add(User(email="demo@example.com", password_hash="x", full_name="Demo User", role="candidate"))
        db.session.commit()
    (tmp_path / "uploads" / "resumes").mkdir(parents=True)
    (tmp_path / "uploads" / "resumes" / "file.pdf").write_bytes(b"%PDF-test")

    message = clear_demo_data(app, "YES")

    assert message.startswith("Demo data cleared")
    assert not (tmp_path / "uploads" / "resumes" / "file.pdf").exists()
    with app.app_context():
        assert db.session.query(User).count() == 0
