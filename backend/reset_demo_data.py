"""Clear ALL local demo data: accounts, resumes, screenings, history, and uploaded files.

Run it on your own computer only. It refuses to touch anything except a local SQLite database,
so it can never clear a hosted (MySQL) database by accident.

Usage (in the backend folder, with the virtual environment active):
    set DATABASE_URL=sqlite:///dev.db
    python reset_demo_data.py
"""
import shutil
import sys
from pathlib import Path

from app import create_app
from app.extensions import db


def clear_demo_data(app, answer: str) -> str:
    uri = app.config["SQLALCHEMY_DATABASE_URI"]
    if not uri.startswith("sqlite"):
        return "Refused: this tool only clears a local SQLite demo database."
    if ":memory:" in uri:
        return "Nothing to clear: this is the in-memory test database."
    if answer.strip() != "YES":
        return "Cancelled. Nothing was deleted."

    with app.app_context():
        db.session.remove()
        db.drop_all()
        db.create_all()

    uploads = Path(app.config["LOCAL_STORAGE_DIR"])
    if uploads.exists():
        shutil.rmtree(uploads)
    uploads.mkdir(parents=True, exist_ok=True)
    return "Demo data cleared. The database and uploads folder are empty and ready to use."


def main() -> None:
    app = create_app()
    print("This permanently deletes ALL local accounts, resumes, screenings, history, and uploaded files.")
    message = clear_demo_data(app, input("Type YES to continue: "))
    print(message)
    sys.exit(0 if message.startswith(("Demo data cleared", "Cancelled", "Nothing")) else 1)


if __name__ == "__main__":
    main()
