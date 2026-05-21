"""User model.

SECURITY NOTE: Passwords are hashed with Argon2id via argon2-cffi. Plaintext is
never stored, logged, or returned. Verification uses argon2's constant-time
compare. This is a sensitive path - see rule 11-cryptography and 20-human-review.
"""
from __future__ import annotations

from datetime import datetime, timezone

from argon2.exceptions import InvalidHashError, VerifyMismatchError
from flask_login import UserMixin
from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..extensions import db, password_hasher


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )

    folders = relationship(
        "Folder", back_populates="owner", cascade="all, delete-orphan", lazy="dynamic"
    )
    notes = relationship(
        "Note", back_populates="owner", cascade="all, delete-orphan", lazy="dynamic"
    )

    def set_password(self, plaintext: str) -> None:
        self.password_hash = password_hasher.hash(plaintext)

    def check_password(self, plaintext: str) -> bool:
        try:
            password_hasher.verify(self.password_hash, plaintext)
        except (VerifyMismatchError, InvalidHashError):
            return False
        if password_hasher.check_needs_rehash(self.password_hash):
            self.password_hash = password_hasher.hash(plaintext)
        return True

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email!r}>"
