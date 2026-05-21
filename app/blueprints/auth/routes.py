"""Authentication routes.

SENSITIVE PATH (rule 20-human-review): authentication. Any change here should
flag in PR description and request security-team review.

- Argon2id password hashing via User.set_password / check_password.
- Constant-time verification by argon2-cffi.
- Rate-limited to slow credential stuffing.
- Generic "invalid email or password" message to avoid user enumeration.
- Logs never include the password; only the email + outcome.
"""
from __future__ import annotations

from urllib.parse import urlparse

from flask import current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy.exc import IntegrityError

from ...extensions import db, limiter
from ...models.user import User
from . import auth_bp
from .forms import LoginForm, RegisterForm


def _safe_next(target: str | None) -> str:
    """Only redirect to same-host relative paths; prevents open-redirect."""
    if not target:
        return url_for("main.app_shell")
    parsed = urlparse(target)
    if parsed.netloc or parsed.scheme or not parsed.path.startswith("/"):
        return url_for("main.app_shell")
    return target


@auth_bp.route("/register", methods=["GET", "POST"])
@limiter.limit("5 per minute; 30 per hour")
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.app_shell"))

    form = RegisterForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        user = User(email=email)
        user.set_password(form.password.data)
        db.session.add(user)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            # Generic message - do not confirm whether email is already registered.
            flash("Could not create account. Try a different email or sign in.", "danger")
            current_app.logger.info("register: duplicate or invalid email attempt")
            return render_template("auth/register.html", form=form), 400

        current_app.logger.info("register: success user_id=%s", user.id)
        login_user(user)
        return redirect(url_for("main.app_shell"))

    return render_template("auth/register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("5 per minute; 30 per hour")
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.app_shell"))

    form = LoginForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        user = db.session.execute(
            db.select(User).filter_by(email=email)
        ).scalar_one_or_none()

        if user is None or not user.check_password(form.password.data):
            # Same message + same code path regardless of which leg failed.
            flash("Invalid email or password.", "danger")
            current_app.logger.info("login: failure email_hash=%s", hash(email))
            return render_template("auth/login.html", form=form), 401

        login_user(user, remember=False)
        db.session.commit()  # may flush a rehash
        current_app.logger.info("login: success user_id=%s", user.id)
        return redirect(_safe_next(request.args.get("next")))

    return render_template("auth/login.html", form=form)


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    uid = current_user.id
    logout_user()
    current_app.logger.info("logout: user_id=%s", uid)
    return redirect(url_for("auth.login"))
