"""Note model. Stores raw markdown; HTML is rendered + sanitized on read."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..extensions import db


class Note(db.Model):
    __tablename__ = "notes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False, default="Untitled")
    content_md: Mapped[str] = mapped_column(Text, nullable=False, default="")

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    folder_id: Mapped[int | None] = mapped_column(
        ForeignKey("folders.id", ondelete="SET NULL"), nullable=True, index=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    owner = relationship("User", back_populates="notes")
    folder = relationship("Folder", back_populates="notes")

    __table_args__ = (
        Index("ix_note_user_updated", "user_id", "updated_at"),
        Index("ix_note_user_folder", "user_id", "folder_id"),
    )

    def to_dict(self, *, include_content: bool = True, rendered_html: str | None = None) -> dict:
        data = {
            "id": self.id,
            "title": self.title,
            "folder_id": self.folder_id,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }
        if include_content:
            data["content_md"] = self.content_md
        if rendered_html is not None:
            data["content_html"] = rendered_html
        return data
