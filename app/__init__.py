"""Flask application factory."""
from __future__ import annotations

import logging
import os
from pathlib import Path

from flask import Flask, jsonify

from config import BaseConfig, get_config

from .extensions import csrf, db, limiter, login_manager, migrate


def create_app(config_class: type[BaseConfig] | None = None) -> Flask:
    app = Flask(
        __name__,
        instance_relative_config=True,
        template_folder="templates",
        static_folder="static",
    )
    app.config.from_object(config_class or get_config())

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)

    _configure_logging(app)
    _init_extensions(app)
    _register_blueprints(app)
    _register_security_headers(app)
    _register_error_handlers(app)

    return app


def _init_extensions(app: Flask) -> None:
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message_category = "warning"
    csrf.init_app(app)
    limiter.init_app(app)

    from .models.user import User  # local import to avoid circular dep

    @login_manager.user_loader
    def load_user(user_id: str):  # noqa: ANN202
        try:
            return db.session.get(User, int(user_id))
        except (TypeError, ValueError):
            return None


def _register_blueprints(app: Flask) -> None:
    from .blueprints.auth import auth_bp
    from .blueprints.folders import folders_bp
    from .blueprints.main import main_bp
    from .blueprints.notes import notes_bp
    from .blueprints.search import search_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(notes_bp, url_prefix="/api/notes")
    app.register_blueprint(folders_bp, url_prefix="/api/folders")
    app.register_blueprint(search_bp, url_prefix="/api/search")


def _register_security_headers(app: Flask) -> None:
    """Baseline security headers on every response.

    CSP is strict: scripts/styles only from self and the pinned jsDelivr CDN with SRI.
    No 'unsafe-inline' / 'unsafe-eval'. If you add an inline <script>, switch to a
    nonce-based CSP rather than weakening this.
    """
    csp = (
        "default-src 'self'; "
        "script-src 'self' https://cdn.jsdelivr.net; "
        "style-src 'self' https://cdn.jsdelivr.net; "
        "img-src 'self' data:; "
        "font-src 'self' https://cdn.jsdelivr.net; "
        "connect-src 'self'; "
        "frame-ancestors 'none'; "
        "base-uri 'self'; "
        "form-action 'self'"
    )

    @app.after_request
    def _set_headers(response):  # noqa: ANN202
        response.headers.setdefault("Content-Security-Policy", csp)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        if not app.debug:
            response.headers.setdefault(
                "Strict-Transport-Security",
                "max-age=31536000; includeSubDomains",
            )
        return response


def _register_error_handlers(app: Flask) -> None:
    @app.errorhandler(404)
    def _404(_e):  # noqa: ANN202
        return jsonify(error="not_found"), 404

    @app.errorhandler(403)
    def _403(_e):  # noqa: ANN202
        return jsonify(error="forbidden"), 403

    @app.errorhandler(429)
    def _429(_e):  # noqa: ANN202
        return jsonify(error="rate_limited"), 429


def _configure_logging(app: Flask) -> None:
    level = logging.DEBUG if app.debug else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    if os.environ.get("FLASK_ENV", "").lower() == "production":
        app.logger.info("NoteIt starting in production mode")
