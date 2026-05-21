"""Folder CRUD. Every query filters by current_user.id."""
from __future__ import annotations

from flask import current_app, jsonify, request
from flask_login import current_user, login_required
from sqlalchemy.exc import IntegrityError

from ...extensions import db
from ...models.folder import Folder
from ...utils.decorators import get_owned_or_404
from . import folders_bp


def _validate_name(raw: str | None, max_len: int) -> str | None:
    if not isinstance(raw, str):
        return None
    name = raw.strip()
    if not (1 <= len(name) <= max_len):
        return None
    return name


@folders_bp.route("", methods=["GET"])
@login_required
def list_folders():
    rows = (
        db.session.execute(
            db.select(Folder).filter_by(user_id=current_user.id).order_by(Folder.name.asc())
        )
        .scalars()
        .all()
    )
    return jsonify(folders=[f.to_dict() for f in rows])


@folders_bp.route("", methods=["POST"])
@login_required
def create_folder():
    payload = request.get_json(silent=True) or {}
    name = _validate_name(payload.get("name"), current_app.config["MAX_FOLDER_NAME_LEN"])
    if name is None:
        return jsonify(error="invalid_name"), 400

    folder = Folder(name=name, user_id=current_user.id)
    db.session.add(folder)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify(error="duplicate_name"), 409
    return jsonify(folder=folder.to_dict()), 201


@folders_bp.route("/<int:folder_id>", methods=["PATCH"])
@login_required
def rename_folder(folder_id: int):
    folder = get_owned_or_404(Folder, folder_id)
    payload = request.get_json(silent=True) or {}
    name = _validate_name(payload.get("name"), current_app.config["MAX_FOLDER_NAME_LEN"])
    if name is None:
        return jsonify(error="invalid_name"), 400

    folder.name = name
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify(error="duplicate_name"), 409
    return jsonify(folder=folder.to_dict())


@folders_bp.route("/<int:folder_id>", methods=["DELETE"])
@login_required
def delete_folder(folder_id: int):
    folder = get_owned_or_404(Folder, folder_id)
    db.session.delete(folder)
    db.session.commit()
    return "", 204
