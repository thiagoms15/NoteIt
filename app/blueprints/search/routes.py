"""Search across the current user's notes.

Uses parameterized SQL via SQLAlchemy ORM (no string interpolation). LIKE
patterns are built from escaped user input. Results are always filtered by
current_user.id so a user can never search across another user's notes.
"""
from __future__ import annotations

from flask import jsonify, request
from flask_login import current_user, login_required
from sqlalchemy import or_

from ...extensions import db
from ...models.note import Note
from . import search_bp

_MAX_QUERY_LEN = 200
_MAX_RESULTS = 50


def _escape_like(term: str) -> str:
    # Escape SQL LIKE wildcards so user-supplied % and _ are literal.
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


@search_bp.route("", methods=["GET"])
@login_required
def search_notes():
    raw = request.args.get("q", "").strip()
    if not raw:
        return jsonify(results=[])
    if len(raw) > _MAX_QUERY_LEN:
        return jsonify(error="query_too_long"), 400

    pattern = f"%{_escape_like(raw)}%"
    stmt = (
        db.select(Note)
        .filter(Note.user_id == current_user.id)
        .filter(
            or_(
                Note.title.ilike(pattern, escape="\\"),
                Note.content_md.ilike(pattern, escape="\\"),
            )
        )
        .order_by(Note.updated_at.desc())
        .limit(_MAX_RESULTS)
    )
    rows = db.session.execute(stmt).scalars().all()
    return jsonify(results=[n.to_dict(include_content=False) for n in rows])
