"""Resume upload, storage, and access rules. Shared by the HR and candidate portals."""
import hashlib
import io
import logging
import os
import re
import zipfile

from flask import current_app

from ..extensions import db
from ..models import Resume, ScreeningResult, UserRole
from ..utils.errors import AppError, ConflictError, NotFoundError, ValidationError
from . import resume_parser
from .storage import StorageError, build_storage, new_object_key

logger = logging.getLogger(__name__)

MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_FILES_PER_UPLOAD_HR = 50
CONTENT_TYPES = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


def _safe_filename(name) -> str:
    base = os.path.basename(name or "")
    base = re.sub(r"[\x00-\x1f\x7f]", "", base).strip()
    return base[:200] or "resume"


def _validate_and_read(file_storage):
    name = _safe_filename(file_storage.filename)
    extension = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if extension not in current_app.config["ALLOWED_RESUME_EXTENSIONS"]:
        raise ValidationError("Only PDF and DOCX files are accepted.")

    data = file_storage.read(MAX_FILE_BYTES + 1)
    if not data:
        raise ValidationError("The file is empty.")
    if len(data) > MAX_FILE_BYTES:
        raise ValidationError("The file is larger than 10 MB.")

    # Check the file's real contents, not just its name.
    if extension == "pdf":
        if not data.startswith(b"%PDF-"):
            raise ValidationError("This file is not a valid PDF.")
    else:
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                names = archive.namelist()
        except zipfile.BadZipFile:
            raise ValidationError("This file is not a valid Word document.")
        if "word/document.xml" not in names:
            raise ValidationError("This file is not a valid Word document.")
    return name, extension, data


def _store_one(owner, file_storage) -> Resume:
    name, extension, data = _validate_and_read(file_storage)

    digest = hashlib.sha256(data).hexdigest()
    duplicate = db.session.execute(
        db.select(Resume.id).where(Resume.owner_id == owner.id, Resume.sha256 == digest)
    ).first()
    if duplicate:
        raise ConflictError("This resume was already uploaded.", code="duplicate_resume")

    try:
        parsed = resume_parser.parse_resume(
            resume_parser.extract_text(data, extension, current_app.config.get("TESSERACT_CMD"))
        )
        status, error = "ready", None
    except resume_parser.ResumeParseError as exc:
        parsed, status, error = None, "failed", str(exc)

    key = new_object_key(owner.id, extension)
    storage = build_storage(current_app.config)
    try:
        storage.put(key, data, CONTENT_TYPES[extension])
    except StorageError as exc:
        raise _service_unavailable() from exc

    resume = Resume(
        owner_id=owner.id,
        original_filename=name,
        file_extension=extension,
        content_type=CONTENT_TYPES[extension],
        size_bytes=len(data),
        sha256=digest,
        storage_key=key,
        parse_status=status,
        parse_error=error,
        parsed_data=parsed,
    )
    db.session.add(resume)
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        _delete_object(storage, key)  # don't leave an orphaned file behind
        raise
    return resume


def _service_unavailable() -> AppError:
    error = AppError("File storage is unavailable. Please try again.", code="storage_unavailable")
    error.status_code = 503
    return error


def _delete_object(storage, key) -> None:
    try:
        storage.delete(key)
    except Exception:
        # Log the key only, never the file contents or personal details.
        logger.warning("Could not delete stored object %s", key)


def upload_many(owner, files) -> list[dict]:
    """Store each file independently. One bad file doesn't stop the others."""
    files = [f for f in files if f and f.filename]
    if not files:
        raise ValidationError("Choose at least one file to upload.", code="no_files")

    if owner.role is UserRole.CANDIDATE:
        if len(files) > 1:
            raise ValidationError("Job seekers can upload one resume at a time.")
        existing = db.session.execute(
            db.select(db.func.count(Resume.id)).where(Resume.owner_id == owner.id)
        ).scalar_one()
        if existing >= 1:
            raise ConflictError(
                "You already have a resume. Delete it before uploading a new one.", code="resume_limit"
            )
    elif len(files) > MAX_FILES_PER_UPLOAD_HR:
        raise ValidationError(f"You can upload up to {MAX_FILES_PER_UPLOAD_HR} files at once.")

    results = []
    for file_storage in files:
        try:
            resume = _store_one(owner, file_storage)
            results.append({"file": resume.original_filename, "status": "created", "resume": resume.to_dict()})
        except AppError as exc:
            results.append({"file": _safe_filename(file_storage.filename), "status": "error", "message": exc.message})
    return results


def list_resumes(owner) -> list[Resume]:
    return list(
        db.session.execute(
            db.select(Resume).where(Resume.owner_id == owner.id).order_by(Resume.created_at.desc(), Resume.id.desc())
        ).scalars()
    )


def get_owned_resume(owner, resume_id: int) -> Resume:
    # Filtering by owner means someone else's resume looks exactly like a missing one.
    resume = db.session.execute(
        db.select(Resume).where(Resume.id == resume_id, Resume.owner_id == owner.id)
    ).scalar_one_or_none()
    if resume is None:
        raise NotFoundError("Resume not found.")
    return resume


def delete_resume(owner, resume_id: int) -> None:
    resume = get_owned_resume(owner, resume_id)
    _delete_object(build_storage(current_app.config), resume.storage_key)
    db.session.execute(db.delete(ScreeningResult).where(ScreeningResult.resume_id == resume.id))
    db.session.delete(resume)
    db.session.commit()
