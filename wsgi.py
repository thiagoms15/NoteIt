"""WSGI entrypoint. Run with `flask --app wsgi.py run` or via gunicorn in prod."""
from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run()
