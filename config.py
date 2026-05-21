"""Application configuration.

Loads from environment so that secrets stay out of source. See `.env.example`.
"""
from __future__ import annotations

import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _require_secret_key(default: str | None = None) -> str:
    key = os.environ.get("SECRET_KEY", default)
    if not key:
        raise RuntimeError(
            "SECRET_KEY is not set. Generate one with "
            "`python -c \"import secrets; print(secrets.token_urlsafe(64))\"` "
            "and put it in .env"
        )
    if len(key) < 32:
        raise RuntimeError("SECRET_KEY must be at least 32 characters")
    return key


class BaseConfig:
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{BASE_DIR / 'instance' / 'noteit.db'}"
    )

    # Session cookies: defaults are strict; DevConfig relaxes Secure for http://localhost.
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = True
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)

    # Flask-WTF
    WTF_CSRF_TIME_LIMIT = 60 * 60 * 8

    # Note input caps (defense-in-depth alongside form validation)
    MAX_NOTE_TITLE_LEN = 200
    MAX_NOTE_CONTENT_LEN = 200_000  # ~200 KB of markdown per note
    MAX_FOLDER_NAME_LEN = 100


class DevConfig(BaseConfig):
    DEBUG = True
    SECRET_KEY = _require_secret_key(default="dev-only-insecure-key-do-not-use-in-prod-xxxxxxxxxx")
    SESSION_COOKIE_SECURE = False  # allow http://localhost in dev


class TestConfig(BaseConfig):
    TESTING = True
    SECRET_KEY = "test-only-secret-key-not-used-anywhere-real-xxxxxxxxxx"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False
    SESSION_COOKIE_SECURE = False


class ProdConfig(BaseConfig):
    DEBUG = False
    SECRET_KEY = _require_secret_key()
    PREFERRED_URL_SCHEME = "https"


CONFIG_MAP = {
    "development": DevConfig,
    "testing": TestConfig,
    "production": ProdConfig,
}


def get_config() -> type[BaseConfig]:
    env = os.environ.get("FLASK_ENV", "development").lower()
    return CONFIG_MAP.get(env, DevConfig)
