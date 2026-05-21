"""Note CRUD. All queries scoped to current_user.id; markdown rendered+sanitized."""
from __future__ import annotations

from flask import current_app, jsonify, request
from flask_login import current_user, login_required

from ...extensions import db
from ...models.folder import Folder
from ...models.note import Note
from ...utils.decorators import get_owned_or_404
from ...utils.markdown import render_markdown
from . import notes_bp


def _resolve_folder_id(raw, *, allow_none: bool = True) -> tuple[int | None, str | None]:
    """Return (folder_id, error). folder_id is validated to belong to current_user."""
    if raw is None or raw == "":
        if allow_none:
            return None, None
        return None, "missing_folder_id"
    try:
        folder_id = int(raw)
    except (TypeError, ValueError):
        return None, "invalid_folder_id"
    folder = db.session.get(Folder, folder_id)
    if folder is None or folder.user_id != current_user.id:
        return None, "folder_not_found"
    return folder_id, None


def _validate_title(raw, max_len: int) -> str:
    if not isinstance(raw, str):
        return "Untitled"
    title = raw.strip() or "Untitled"
    return title[:max_len]


def _validate_content(raw, max_len: int) -> tuple[str | None, str | None]:
    if raw is None:
        return "", None
    if not isinstance(raw, str):
        return None, "invalid_content"
    if len(raw) > max_len:
        return None, "content_too_large"
    return raw, None


@notes_bp.route("", methods=["GET"])
@login_required
def list_notes():
    q = db.select(Note).filter_by(user_id=current_user.id)

    folder_param = request.args.get("folder_id")
    if folder_param is not None:
        folder_id, err = _resolve_folder_id(folder_param)
        if err:
            return jsonify(error=err), 400
        if folder_id is not None:
            q = q.filter(Note.folder_id == folder_id)

    rows = (
        db.session.execute(q.order_by(Note.updated_at.desc())).scalars().all()
    )
    return jsonify(notes=[n.to_dict(include_content=False) for n in rows])


@notes_bp.route("", methods=["POST"])
@login_required
def create_note():
    payload = request.get_json(silent=True) or {}
    title = _validate_title(payload.get("title"), current_app.config["MAX_NOTE_TITLE_LEN"])
    content, err = _validate_content(
        payload.get("content_md"), current_app.config["MAX_NOTE_CONTENT_LEN"]
    )
    if err:
        return jsonify(error=err), 400

    folder_id, err = _resolve_folder_id(payload.get("folder_id"))
    if err:
        return jsonify(error=err), 400

    note = Note(
        title=title,
        content_md=content or "",
        user_id=current_user.id,
        folder_id=folder_id,
    )
    db.session.add(note)
    db.session.commit()
    return jsonify(note=note.to_dict(rendered_html=render_markdown(note.content_md))), 201


@notes_bp.route("/<int:note_id>", methods=["GET"])
@login_required
def get_note(note_id: int):
    note = get_owned_or_404(Note, note_id)
    return jsonify(note=note.to_dict(rendered_html=render_markdown(note.content_md)))


@notes_bp.route("/<int:note_id>", methods=["PATCH"])
@login_required
def update_note(note_id: int):
    note = get_owned_or_404(Note, note_id)
    payload = request.get_json(silent=True) or {}

    if "title" in payload:
        note.title = _validate_title(
            payload.get("title"), current_app.config["MAX_NOTE_TITLE_LEN"]
        )
    if "content_md" in payload:
        content, err = _validate_content(
            payload.get("content_md"), current_app.config["MAX_NOTE_CONTENT_LEN"]
        )
        if err:
            return jsonify(error=err), 400
        note.content_md = content or ""
    if "folder_id" in payload:
        folder_id, err = _resolve_folder_id(payload.get("folder_id"))
        if err:
            return jsonify(error=err), 400
        note.folder_id = folder_id

    db.session.commit()
    return jsonify(note=note.to_dict(rendered_html=render_markdown(note.content_md)))


@notes_bp.route("/<int:note_id>", methods=["DELETE"])
@login_required
def delete_note(note_id: int):
    note = get_owned_or_404(Note, note_id)
    db.session.delete(note)
    db.session.commit()
    return "", 204
