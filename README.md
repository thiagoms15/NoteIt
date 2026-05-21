# NoteIt

A multi-user, desktop-style markdown note-taking app built with Flask, SQLite, and Bootstrap 5.

## Features

- User registration and sign-in (Argon2id password hashing, session cookies, rate limiting)
- Folders (per-user, unique names)
- Markdown notes (server-rendered + sanitized, with client-side preview)
- Cross-note search (user-scoped)
- 3-pane desktop layout (folders / notes / editor)

## Run locally

```bash
cd NoteIt

python3 -m venv venv
source venv/bin/activate                  # Windows: venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt

cp .env.example .env
# Edit .env and set SECRET_KEY:
python -c "import secrets; print(secrets.token_urlsafe(64))"

flask --app wsgi.py db upgrade            # apply migrations (first time)
flask --app wsgi.py run --debug           # http://127.0.0.1:5000
```

If you change the models, regenerate a migration:

```bash
flask --app wsgi.py db migrate -m "describe change"
flask --app wsgi.py db upgrade
```

## Tests

```bash
source venv/bin/activate
pip install -r requirements-dev.txt
pytest -q
```

## Project layout

```
app/
  __init__.py          factory, blueprint registration, security headers
  extensions.py        db, login, csrf, limiter, migrate, argon2 hasher
  models/              User, Folder, Note (per-user scoped)
  blueprints/          auth, main, folders, notes, search
  utils/               ownership helper, sanitized markdown renderer
  templates/           Jinja2 templates (base, auth, main shell)
  static/              Bootstrap-based CSS + vanilla JS SPA
tests/                 pytest suite (auth, notes, cross-user authz)
config.py              Dev/Test/Prod config classes
wsgi.py                WSGI entrypoint
requirements.txt       pinned dependencies
.env.example           sample env file (.env is gitignored)
```

## Security notes

Authentication, session handling, and authorization are sensitive paths. Any
change touching `app/blueprints/auth/`, `app/models/user.py`, or the security
headers / CSP in `app/__init__.py` should be flagged for security review.

Baseline controls in place:

- Argon2id password hashing (`argon2-cffi`); `User.check_password` rehashes when params change
- Flask-Login session cookies: `HttpOnly`, `SameSite=Lax`, `Secure` in production
- CSRF protection via `Flask-WTF`; SPA sends `X-CSRFToken` header (from `<meta name="csrf-token">`)
- Per-user query scoping (`get_owned_or_404`) — IDOR-resistant
- Rate limiting on `/auth/login` and `/auth/register` (5/min, 30/hr per IP)
- Server-side markdown sanitization via `bleach` allowlist, plus client-side `DOMPurify`
- Strict Content-Security-Policy (`'self'` + jsDelivr CDN with SRI), no `unsafe-inline` / `unsafe-eval`
- Generic "invalid email or password" message — no user enumeration
- SQL injection-safe (SQLAlchemy ORM, parameterized queries, escaped LIKE patterns)

## Out of scope for v1

- Password reset (needs SMTP wiring + threat-model)
- File/image attachments (file-upload threat surface)
- Note sharing between users
- OAuth / SSO
