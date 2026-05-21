"""Ownership / authorization helpers.

The single most common authorization bug in CRUD apps is IDOR - a logged-in
user looks up another user's row by ID. `get_owned_or_404` filters every read
by `current_user.id` so the row is invisible (404, not 403) if not owned.
"""
from __future__ import annotations

from typing import TypeVar

from flask import abort
from flask_login import current_user

from ..extensions import db

T = TypeVar("T")


def get_owned_or_404(model: type[T], obj_id: int) -> T:
    """Return the row if it exists AND belongs to current_user, else 404."""
    if not current_user.is_authenticated:
        abort(401)
    obj = db.session.get(model, obj_id)
    if obj is None or getattr(obj, "user_id", None) != current_user.id:
        abort(404)
    return obj
