import enum
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..extensions import db


class UserRole(enum.Enum):
    HR = "hr"
    CANDIDATE = "candidate"


class User(db.Model):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, native_enum=False, length=20, values_callable=lambda e: [m.value for m in e]),
        nullable=False,
        index=True,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="1")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )

    candidate_profile: Mapped[Optional["CandidateProfile"]] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    hr_profile: Mapped[Optional["HRProfile"]] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )

    def to_dict(self) -> dict:
        """Public representation. Never includes the password hash."""
        data = {
            "id": self.id,
            "email": self.email,
            "full_name": self.full_name,
            "role": self.role.value,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if self.candidate_profile is not None:
            data.update(
                headline=self.candidate_profile.headline,
                phone=self.candidate_profile.phone,
                location=self.candidate_profile.location,
            )
        if self.hr_profile is not None:
            data.update(
                company_name=self.hr_profile.company_name,
                job_title=self.hr_profile.job_title,
            )
        return data


class CandidateProfile(db.Model):
    __tablename__ = "candidate_profiles"

    # One profile per user. The shared primary key enforces the 1:1 relationship.
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    headline: Mapped[Optional[str]] = mapped_column(String(160))
    phone: Mapped[Optional[str]] = mapped_column(String(30))
    location: Mapped[Optional[str]] = mapped_column(String(120))

    user: Mapped["User"] = relationship(back_populates="candidate_profile")


class HRProfile(db.Model):
    __tablename__ = "hr_profiles"

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    company_name: Mapped[str] = mapped_column(String(160), nullable=False)
    job_title: Mapped[Optional[str]] = mapped_column(String(120))

    user: Mapped["User"] = relationship(back_populates="hr_profile")
