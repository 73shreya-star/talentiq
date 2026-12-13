from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from ..extensions import db


class Resume(db.Model):
    """One uploaded resume. The file itself lives in private object storage, referenced by storage_key."""

    __tablename__ = "resumes"
    __table_args__ = (UniqueConstraint("owner_id", "sha256", name="uq_resume_owner_hash"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_extension: Mapped[str] = mapped_column(String(4), nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    parse_status: Mapped[str] = mapped_column(String(20), nullable=False)  # "ready" or "failed"
    parse_error: Mapped[Optional[str]] = mapped_column(String(255))
    parsed_data: Mapped[Optional[dict]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())

    def to_dict(self) -> dict:
        """Public view. Never includes the storage key, file hash, or owner details."""
        return {
            "id": self.id,
            "original_filename": self.original_filename,
            "file_type": self.file_extension,
            "size_bytes": self.size_bytes,
            "uploaded_at": self.created_at.isoformat() if self.created_at else None,
            "parse_status": self.parse_status,
            "parse_error": self.parse_error,
            "parsed": self.parsed_data,
        }
